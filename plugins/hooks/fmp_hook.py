"""
Custom Airflow Hook for Financial Modeling Prep (FMP) API
"""
from typing import Dict, List, Optional
import time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from airflow.hooks.base import BaseHook
from airflow.models import Variable
from airflow.exceptions import AirflowException


class FMPHook(BaseHook):
    """
    Hook for interacting with Financial Modeling Prep API

    Provides:
    - API authentication
    - Rate limiting
    - Retry logic with exponential backoff
    - Response validation
    - Error handling
    """

    def __init__(
        self,
        api_key_var: str = "FMP_API_KEY",
        base_url: str = "https://financialmodelingprep.com/stable",
        timeout: int = 30,
        max_retries: int = 3,
        backoff_factor: float = 1.0
    ):
        """
        Initialize FMP Hook

        Args:
            api_key_var: Airflow Variable name containing FMP API key
            base_url: Base URL for FMP API
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
            backoff_factor: Backoff factor for retries
        """
        super().__init__()
        self.api_key_var = api_key_var
        self.base_url = base_url.rstrip('/')
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor
        self._session = None

    def get_conn(self) -> requests.Session:
        """
        Get or create a requests session with retry logic

        Returns:
            Configured requests Session
        """
        if self._session is None:
            self._session = requests.Session()

            # Configure retry strategy
            retry_strategy = Retry(
                total=self.max_retries,
                backoff_factor=self.backoff_factor,
                status_forcelist=[429, 500, 502, 503, 504],
                allowed_methods=["GET", "POST"]
            )

            adapter = HTTPAdapter(max_retries=retry_strategy)
            self._session.mount("http://", adapter)
            self._session.mount("https://", adapter)

        return self._session

    def _get_api_key(self) -> str:
        """
        Retrieve API key from Airflow Variables

        Returns:
            FMP API key

        Raises:
            AirflowException: If API key is not found
        """
        try:
            api_key = Variable.get(self.api_key_var)
            if not api_key:
                raise AirflowException(f"API key variable '{self.api_key_var}' is empty")
            return api_key
        except KeyError:
            raise AirflowException(f"API key variable '{self.api_key_var}' not found in Airflow Variables")

    def _make_request(
        self,
        endpoint: str,
        params: Optional[Dict] = None
    ) -> Dict:
        """
        Make HTTP request to FMP API

        Args:
            endpoint: API endpoint (e.g., '/profile')
            params: Query parameters

        Returns:
            JSON response as dictionary

        Raises:
            AirflowException: If request fails
        """
        api_key = self._get_api_key()
        session = self.get_conn()

        # Prepare request
        url = f"{self.base_url}{endpoint}"
        params = params or {}
        params['apikey'] = api_key

        self.log.info(f"Making request to FMP API: {endpoint}")

        try:
            response = session.get(
                url,
                params=params,
                timeout=self.timeout
            )
            response.raise_for_status()

            data = response.json()
            self.log.info(f"Successfully fetched data from {endpoint}")

            return data

        except requests.exceptions.HTTPError as e:
            error_msg = f"HTTP error occurred: {e}"
            if hasattr(e.response, 'text'):
                error_msg += f" - Response: {e.response.text}"
            self.log.error(error_msg)
            raise AirflowException(error_msg)

        except requests.exceptions.Timeout:
            error_msg = f"Request timeout after {self.timeout} seconds"
            self.log.error(error_msg)
            raise AirflowException(error_msg)

        except requests.exceptions.RequestException as e:
            error_msg = f"Request failed: {e}"
            self.log.error(error_msg)
            raise AirflowException(error_msg)

        except ValueError as e:
            error_msg = f"Failed to parse JSON response: {e}"
            self.log.error(error_msg)
            raise AirflowException(error_msg)

    def get_company_profile(self, symbol: str) -> Dict:
        """
        Get company profile for a given stock symbol

        Args:
            symbol: Stock symbol (e.g., 'AAPL')

        Returns:
            Company profile data as dictionary

        Raises:
            AirflowException: If request fails or data is invalid
        """
        self.log.info(f"Fetching company profile for symbol: {symbol}")

        data = self._make_request(
            endpoint="/profile",
            params={"symbol": symbol}
        )

        # Validate response
        if not data:
            raise AirflowException(f"Empty response for symbol: {symbol}")

        # FMP API returns a list, get first item
        if isinstance(data, list):
            if len(data) == 0:
                raise AirflowException(f"No data found for symbol: {symbol}")
            data = data[0]

        # Validate required fields
        required_fields = ['symbol']
        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            raise AirflowException(
                f"Missing required fields in response for {symbol}: {missing_fields}"
            )

        self.log.info(f"Successfully validated profile data for {symbol}")
        return data

    def get_multiple_profiles(
        self,
        symbols: List[str],
        rate_limit_delay: float = 0.2
    ) -> Dict[str, Dict]:
        """
        Get company profiles for multiple symbols

        Args:
            symbols: List of stock symbols
            rate_limit_delay: Delay between requests in seconds

        Returns:
            Dictionary mapping symbols to their profile data
        """
        self.log.info(f"Fetching profiles for {len(symbols)} symbols")

        results = {}
        failed_symbols = []

        for i, symbol in enumerate(symbols):
            try:
                profile = self.get_company_profile(symbol)
                results[symbol] = profile

                # Rate limiting
                if i < len(symbols) - 1:
                    time.sleep(rate_limit_delay)

            except AirflowException as e:
                self.log.error(f"Failed to fetch profile for {symbol}: {e}")
                failed_symbols.append(symbol)

        if failed_symbols:
            self.log.warning(f"Failed to fetch profiles for: {failed_symbols}")

        self.log.info(f"Successfully fetched {len(results)} out of {len(symbols)} profiles")

        return results

    def test_connection(self) -> bool:
        """
        Test the FMP API connection

        Returns:
            True if connection is successful

        Raises:
            AirflowException: If connection test fails
        """
        self.log.info("Testing FMP API connection")

        try:
            # Test with a simple request
            self.get_company_profile("AAPL")
            self.log.info("FMP API connection test successful")
            return True
        except Exception as e:
            error_msg = f"FMP API connection test failed: {e}"
            self.log.error(error_msg)
            raise AirflowException(error_msg)
