"""
Unit tests for DAG validation
"""
import pytest
from airflow.models import DagBag


class TestDAGValidation:
    """Test suite for DAG validation"""

    @pytest.fixture
    def dagbag(self):
        """Load all DAGs"""
        return DagBag(dag_folder="dags/", include_examples=False)

    def test_no_import_errors(self, dagbag):
        """Test that all DAGs load without import errors"""
        assert len(dagbag.import_errors) == 0, f"DAG import errors: {dagbag.import_errors}"

    def test_dag_loaded(self, dagbag):
        """Test that fmp_stock_pipeline DAG is loaded"""
        assert "fmp_stock_pipeline" in dagbag.dags, "fmp_stock_pipeline DAG not found"

    def test_dag_has_tags(self, dagbag):
        """Test that DAG has appropriate tags"""
        dag = dagbag.get_dag("fmp_stock_pipeline")
        assert dag is not None
        assert len(dag.tags) > 0, "DAG should have tags"
        assert "fmp" in dag.tags or "stocks" in dag.tags

    def test_dag_has_owner(self, dagbag):
        """Test that DAG has an owner"""
        dag = dagbag.get_dag("fmp_stock_pipeline")
        assert dag is not None
        assert dag.default_args.get("owner") is not None

    def test_dag_has_retries(self, dagbag):
        """Test that DAG has retry configuration"""
        dag = dagbag.get_dag("fmp_stock_pipeline")
        assert dag is not None
        assert dag.default_args.get("retries") is not None
        assert dag.default_args.get("retries") > 0

    def test_dag_has_correct_schedule(self, dagbag):
        """Test that DAG has correct schedule"""
        dag = dagbag.get_dag("fmp_stock_pipeline")
        assert dag is not None
        assert dag.schedule_interval == "@daily"

    def test_dag_has_tasks(self, dagbag):
        """Test that DAG has tasks"""
        dag = dagbag.get_dag("fmp_stock_pipeline")
        assert dag is not None
        assert len(dag.tasks) > 0, "DAG should have tasks"

    def test_dag_task_count(self, dagbag):
        """Test that DAG has expected number of tasks"""
        dag = dagbag.get_dag("fmp_stock_pipeline")
        assert dag is not None
        # Should have 3 tasks: fetch_and_upload, load_s3_to_snowflake, send_sns_notification
        assert len(dag.tasks) == 3, f"Expected 3 tasks, found {len(dag.tasks)}"

    def test_dag_task_dependencies(self, dagbag):
        """Test that DAG tasks have correct dependencies"""
        dag = dagbag.get_dag("fmp_stock_pipeline")
        assert dag is not None

        # Get tasks
        fetch_task = dag.get_task("fetch_and_upload_to_s3")
        snowflake_task = dag.get_task("load_s3_to_snowflake")
        sns_task = dag.get_task("send_sns_notification")

        # Check dependencies
        assert snowflake_task in fetch_task.downstream_list
        assert sns_task in snowflake_task.downstream_list

    def test_dag_catchup_disabled(self, dagbag):
        """Test that DAG has catchup disabled"""
        dag = dagbag.get_dag("fmp_stock_pipeline")
        assert dag is not None
        assert dag.catchup is False, "Catchup should be disabled"

    def test_dag_max_active_runs(self, dagbag):
        """Test that DAG has max_active_runs set"""
        dag = dagbag.get_dag("fmp_stock_pipeline")
        assert dag is not None
        assert dag.max_active_runs == 1, "Should only allow 1 active run"
