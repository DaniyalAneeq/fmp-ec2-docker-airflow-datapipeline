"""
Sample unit test for FMP Hook
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from airflow.exceptions import AirflowException

# Mock the imports before importing the hook
import sys
sys.path.insert(0, '/opt/airflow')

from plugins.hooks.fmp_hook import FMPHook


class TestFMPHook:
    """Test suite for FMPHook"""

    @patch('plugins.hooks.fmp_hook.Variable.get')
    def test_get_api_key_success(self, mock_variable):
        """Test successful API key retrieval"""
        mock_variable.return_value = "test_api_key"

        hook = FMPHook()
        api_key = hook._get_api_key()

        assert api_key == "test_api_key"
        mock_variable.assert_called_once_with("FMP_API_KEY")

    @patch('plugins.hooks.fmp_hook.Variable.get')
    def test_get_api_key_not_found(self, mock_variable):
        """Test API key not found raises exception"""
        mock_variable.side_effect = KeyError("FMP_API_KEY")

        hook = FMPHook()

        with pytest.raises(AirflowException, match="API key variable 'FMP_API_KEY' not found"):
            hook._get_api_key()

    @patch('plugins.hooks.fmp_hook.Variable.get')
    def test_get_api_key_empty(self, mock_variable):
        """Test empty API key raises exception"""
        mock_variable.return_value = ""

        hook = FMPHook()

        with pytest.raises(AirflowException, match="API key variable 'FMP_API_KEY' is empty"):
            hook._get_api_key()

    def test_hook_initialization(self):
        """Test hook initialization with default parameters"""
        hook = FMPHook()

        assert hook.api_key_var == "FMP_API_KEY"
        assert hook.base_url == "https://financialmodelingprep.com/stable"
        assert hook.timeout == 30
        assert hook.max_retries == 3

    def test_hook_initialization_custom_params(self):
        """Test hook initialization with custom parameters"""
        hook = FMPHook(
            api_key_var="CUSTOM_API_KEY",
            base_url="https://custom.api.com",
            timeout=60,
            max_retries=5
        )

        assert hook.api_key_var == "CUSTOM_API_KEY"
        assert hook.base_url == "https://custom.api.com"
        assert hook.timeout == 60
        assert hook.max_retries == 5

    @patch('plugins.hooks.fmp_hook.Variable.get')
    @patch('plugins.hooks.fmp_hook.requests.Session')
    def test_make_request_success(self, mock_session_class, mock_variable):
        """Test successful API request"""
        # Mock API key
        mock_variable.return_value = "test_key"

        # Mock session and response
        mock_session = MagicMock()
        mock_response = MagicMock()
        mock_response.json.return_value = {"symbol": "AAPL", "price": 150.0}
        mock_response.raise_for_status = MagicMock()
        mock_session.get.return_value = mock_response
        mock_session_class.return_value = mock_session

        hook = FMPHook()
        result = hook._make_request("/profile", {"symbol": "AAPL"})

        assert result == {"symbol": "AAPL", "price": 150.0}
        mock_session.get.assert_called_once()

    @patch('plugins.hooks.fmp_hook.Variable.get')
    def test_get_company_profile_validates_response(self, mock_variable):
        """Test that get_company_profile validates response structure"""
        mock_variable.return_value = "test_key"

        hook = FMPHook()

        # Mock _make_request to return empty list
        with patch.object(hook, '_make_request', return_value=[]):
            with pytest.raises(AirflowException, match="No data found for symbol"):
                hook.get_company_profile("AAPL")

    @patch('plugins.hooks.fmp_hook.Variable.get')
    @patch.object(FMPHook, '_make_request')
    def test_get_multiple_profiles(self, mock_make_request, mock_variable):
        """Test fetching multiple profiles"""
        mock_variable.return_value = "test_key"
        mock_make_request.return_value = [{"symbol": "AAPL"}]

        hook = FMPHook()

        with patch('time.sleep'):  # Skip sleep in tests
            results = hook.get_multiple_profiles(["AAPL", "MSFT"], rate_limit_delay=0)

        assert len(results) == 2
        assert "AAPL" in results
        assert "MSFT" in results
