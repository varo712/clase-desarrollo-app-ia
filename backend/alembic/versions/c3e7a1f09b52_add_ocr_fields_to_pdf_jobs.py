"""add ocr_engine and error_message to pdf_jobs

Revision ID: c3e7a1f09b52
Revises: a4f2c8e91d03
Create Date: 2026-05-25

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

revision: str = "c3e7a1f09b52"
down_revision: Union[str, None] = "a4f2c8e91d03"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("pdf_jobs", sa.Column("ocr_engine", sa.String(20), nullable=True))
    op.add_column("pdf_jobs", sa.Column("error_message", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("pdf_jobs", "error_message")
    op.drop_column("pdf_jobs", "ocr_engine")
