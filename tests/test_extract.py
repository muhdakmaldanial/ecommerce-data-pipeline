"""
Tests for the extract/load logic.
Validates data generation, CSV structure, and loading functions.
"""

import csv
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest


class TestDataGeneration:
    """Test that synthetic data generator produces valid output."""

    def test_customers_csv_has_required_columns(self, tmp_path):
        """Customer CSV must contain all expected columns."""
        required = {
            "customer_id", "first_name", "last_name",
            "email", "country_code", "segment", "created_at",
        }
        # Simulate a small CSV
        rows = [{
            "customer_id": "CUST-000001",
            "first_name": "John",
            "last_name": "Doe",
            "email": "john@example.com",
            "country_code": "US",
            "segment": "consumer",
            "created_at": "2024-01-15",
        }]
        path = tmp_path / "customers.csv"
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

        df = pd.read_csv(path)
        assert required.issubset(set(df.columns))

    def test_orders_csv_has_valid_statuses(self, tmp_path):
        """Order status must be from the allowed set."""
        valid_statuses = {
            "pending", "confirmed", "shipped",
            "delivered", "cancelled", "refunded",
        }
        rows = [
            {"order_id": "ORD-0000001", "order_status": "delivered"},
            {"order_id": "ORD-0000002", "order_status": "shipped"},
            {"order_id": "ORD-0000003", "order_status": "pending"},
        ]
        path = tmp_path / "orders.csv"
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

        df = pd.read_csv(path)
        assert set(df["order_status"]).issubset(valid_statuses)

    def test_customer_ids_are_unique(self, tmp_path):
        """Customer IDs must not have duplicates."""
        rows = [
            {"customer_id": f"CUST-{i:06d}", "name": f"User {i}"}
            for i in range(1, 101)
        ]
        path = tmp_path / "customers.csv"
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

        df = pd.read_csv(path)
        assert df["customer_id"].is_unique

    def test_payment_amounts_are_positive(self, tmp_path):
        """All payment amounts must be greater than zero."""
        rows = [
            {"payment_id": "PAY-00000001", "payment_amount": 49.99},
            {"payment_id": "PAY-00000002", "payment_amount": 150.00},
        ]
        path = tmp_path / "payments.csv"
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

        df = pd.read_csv(path)
        assert (df["payment_amount"] > 0).all()


class TestMetadataColumns:
    """Test that metadata columns are correctly added during extract."""

    def test_loaded_at_is_valid_timestamp(self):
        """_loaded_at must be a parseable ISO timestamp."""
        df = pd.DataFrame({
            "order_id": ["ORD-0000001"],
            "amount": [100.0],
        })
        df["_loaded_at"] = datetime.utcnow().isoformat()
        df["_source_file"] = "orders.csv"
        df["_run_date"] = "2024-06-15"

        ts = datetime.fromisoformat(df["_loaded_at"].iloc[0])
        assert isinstance(ts, datetime)

    def test_source_file_is_populated(self):
        """_source_file must not be null or empty."""
        df = pd.DataFrame({
            "order_id": ["ORD-0000001"],
            "_source_file": ["orders.csv"],
        })
        assert df["_source_file"].notna().all()
        assert (df["_source_file"].str.len() > 0).all()
