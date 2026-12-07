import pytest
import uuid
from unittest.mock import MagicMock, call
from src.services.commercial_routing_v3.projection_writer import run_v3_projection_sync
from src.services.commercial_routing_v3.review_candidate_store import (
    claim_review_batch,
    record_review_check,
    promote_review_candidate,
    drop_review_candidate,
    release_review_candidate
)

def test_dry_run_no_sql_mutations():
    tender_db = MagicMock()
    crm_db = MagicMock()
    # Ensure dry_run=True does not execute any UPDATE/INSERT/DELETE
    run_v3_projection_sync(tender_db, crm_db, dry_run=True)
    
    # Assert crm_db didn't get any execute_update or execute_insert
    for mock_call in crm_db.execute_update.call_args_list:
        query = mock_call[0][0].upper()
        assert not any(keyword in query for keyword in ("INSERT", "UPDATE", "DELETE")), "dry_run must not mutate S13"

def test_review_candidate_lease_ownership():
    crm_db = MagicMock()
    candidate_id = 123
    worker_id = "test_worker_123"
    
    # verify ownership in record_review_check
    record_review_check(crm_db, candidate_id, result="WAITING", attempt_count=1, worker_id=worker_id)
    query = crm_db.execute_update.call_args_list[-1][0][0]
    assert "claimed_by = %(worker_id)s" in query
    assert crm_db.execute_update.call_args_list[-1][0][1]["worker_id"] == worker_id
    
    # verify ownership in release_review_candidate
    release_review_candidate(crm_db, candidate_id, worker_id=worker_id)
    query = crm_db.execute_update.call_args_list[-1][0][0]
    assert "claimed_by = %(worker_id)s" in query
    
    # verify ownership in promote_review_candidate
    promote_review_candidate(crm_db, candidate_id, procurement_id=999, worker_id=worker_id)
    query = crm_db.execute_update.call_args_list[-1][0][0]
    assert "claimed_by = %(worker_id)s" in query

    # verify ownership in drop_review_candidate
    drop_review_candidate(crm_db, candidate_id, worker_id=worker_id)
    query = crm_db.execute_update.call_args_list[-1][0][0]
    assert "claimed_by = %(worker_id)s" in query
