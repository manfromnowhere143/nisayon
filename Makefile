.PHONY: bootstrap check check-base check-native test format doctor reviewer-proof

bootstrap:
	uv sync --frozen

check: check-base

check-base:
	PYTHONPATH=src uv run --frozen python scripts/check_engineering_standard.py
	uv run --frozen ruff check .
	uv run --frozen ruff format --check .
	uv run --frozen pytest
	uv run --frozen python scripts/check_docs.py

check-native:
	UV_PROJECT_ENVIRONMENT=artifacts/venv-native uv sync --frozen --group native
	UV_PROJECT_ENVIRONMENT=artifacts/venv-native uv run --frozen --group native python -c 'import mujoco, numpy; assert mujoco.__version__ == "3.3.2" and numpy.__version__ == "1.26.4"'
	UV_PROJECT_ENVIRONMENT=artifacts/venv-native NISAYON_REQUIRE_NATIVE=1 uv run --frozen --group native pytest tests/qualification/test_native*.py tests/test_lab_contact.py tests/engine/test_succession*.py -ra

reviewer-proof:
	uv run --frozen python scripts/reviewer_proof.py

test:
	uv run --frozen pytest

format:
	uv run --frozen ruff format .

doctor:
	uv run --frozen nisayon doctor
