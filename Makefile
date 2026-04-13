.DEFAULT_GOAL := install

LEVEL := $(word 2,$(MAKECMDGOALS))
PREFIX := $(shell echo $(LEVEL) | cut -c1)
NUM := $(shell echo $(LEVEL) | cut -c2-)

define GET_MAP_DIR
case "$(PREFIX)" in \
	C) echo "maps/challenger" ;; \
	E) echo "maps/easy" ;; \
	H) echo "maps/hard" ;; \
	M) echo "maps/medium" ;; \
	*) echo "" ;; \
esac
endef

MAP_DIR := $(shell $(GET_MAP_DIR))

install:
	uv sync

run:
		@if [ -z "$(MAP_DIR)" ]; then \
		echo "Unknown prefix '$(PREFIX)'. Using default map."; \
		uv run python3 -m src.main "maps/easy/03_basic_capacity.txt"; \
	else \
		map=$$(ls -d $(MAP_DIR)/$(NUM)_* 2>/dev/null | head -1); \
		if [ -z "$$map" ]; then \
			echo "No map found for $(LEVEL) in $(MAP_DIR). Using default map."; \
			uv run python3 -m src.main "maps/easy/03_basic_capacity.txt"; \
		else \
			uv run python3 -m src.main "$$map"; \
		fi; \
	fi
clean:
	rm -rf __pycache__
	rm -rf src/__pycache__
	rm -rf .pytest_cache
	rm -rf .mypy_cache
	rm -rf .coverage
	rm -rf htmlcov
	rm -rf dist
	rm -rf build
	rm -rf *.egg-info
	rm -f output.txt
	rm -f *.pyc
	rm -rf .venv
	rm -f uv.lock
debug:
	@if [ -z "$(MAP_DIR)" ]; then \
		echo "Unknown prefix '$(PREFIX)'. Using default map."; \
		uv run python3 -m pdb -m src.main "maps/easy/03_basic_capacity.txt"; \
	else \
		map=$$(ls -d $(MAP_DIR)/$(NUM)_* 2>/dev/null | head -1); \
		if [ -z "$$map" ]; then \
			echo "No map found for $(LEVEL) in $(MAP_DIR). Using default map."; \
			uv run python3 -m pdb -m src.main "maps/easy/03_basic_capacity.txt"; \
		else \
			uv run python3 -m pdb -m src.main "$$map"; \
		fi; \
	fi

lint:
	flake8 . --exclude .venv
	mypy . --exclude .venv --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs
%:
	@true