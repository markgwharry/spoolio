"""keep a spool's previous tag identifier as an alias

Revision ID: c3f8a1d27b46
Revises: b7e2c4d91a05
Create Date: 2026-11-30

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c3f8a1d27b46'
down_revision = 'b7e2c4d91a05'
branch_labels = None
depends_on = None


def upgrade():
    inspector = sa.inspect(op.get_bind())
    columns = {column['name'] for column in inspector.get_columns('filament_spool')}
    if 'nfc_tag_alias' not in columns:
        op.add_column(
            'filament_spool',
            sa.Column('nfc_tag_alias', sa.String(length=100), nullable=True),
        )


def downgrade():
    columns = {column['name'] for column in sa.inspect(op.get_bind()).get_columns('filament_spool')}
    if 'nfc_tag_alias' in columns:
        with op.batch_alter_table('filament_spool') as batch_op:
            batch_op.drop_column('nfc_tag_alias')
