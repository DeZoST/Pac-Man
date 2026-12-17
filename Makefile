# ============================================================
#  VARIABLES
# ============================================================

VENV	:= .venv
PIP	:= $(VENV)/bin/pip
PYTHON  := $(VENV)/bin/python3

FLAKE8  := $(VENV)/bin/flake8
EXCLUDE	:= --extend-exclude=$(VENV),$(TEST)
MYPY    := $(VENV)/bin/mypy
PYINST	:= $(VENV)/bin/pyinstaller --noconsole --onefile

MAIN    := pac-man.py
CONFIG	:= config/config.json
RELEASE	:= release/
DIST	:= dist/
TAR	:= pacman-release.tar.gz

# ------------------------------------------------------------
#  Ansi colors
# ------------------------------------------------------------

RESET	:= \033[0m
GRAY	:= \033[1;90m
RED	:= \033[1;91m
GREEN	:= \033[1;92m
YELLOW	:= \033[1;93m
BLUE	:= \033[1;94m
MAGENTA	:= \033[1;95m
CYAN	:= \033[1;96m
WHITE	:= \033[1;97m

# ------------------------------------------------------------
#  Additional commands
# ------------------------------------------------------------

CP	:= /bin/cp
ECHO	:= echo -e
FIND	:= /bin/find
IGNORE	:= 2>/dev/null || true
MKDIR	:= /bin/mkdir
MV	:= /bin/mv
RM	:= /bin/rm -rf

# ============================================================
#  RULES
# ============================================================

.PHONY: install run debug clean lint lint-strict \
       	help test package

# ------------------------------------------------------------
#  Default target
# ------------------------------------------------------------

help:
	@$(ECHO) ""
	@$(ECHO) " $(BLUE)MANDATORY RULES$(RESET)"
	@$(ECHO) ""
	@$(ECHO) "     $(BLUE)install$(RESET)      Install project dependencies"
	@$(ECHO) "     $(BLUE)run$(RESET)          Execute the main script"
	@$(ECHO) "     $(BLUE)debug$(RESET)        Run the main script in debug mode"
	@$(ECHO) "     $(BLUE)clean$(RESET)        Remove temporary files and caches"
	@$(ECHO) "     $(BLUE)lint$(RESET)         Execute flake8 + mypy (standard flags)"
	@$(ECHO) "     $(BLUE)lint-strict$(RESET)  Execute flake8 + mypy --strict"
	@$(ECHO) ""
	@$(ECHO) " $(CYAN)BONUS RULES$(RESET)"
	@$(ECHO) ""
	@$(ECHO) "     $(CYAN)package$(RESET)      Build package for Itch.io"
	@$(ECHO) ""

# ------------------------------------------------------------
#  install - Install project dependencies
# ------------------------------------------------------------

install:
	@if [ ! -d "$(VENV)" ]; then \
		$(ECHO) "$(YELLOW)>>> No venv detected$(RESET)"; \
		$(ECHO) "$(YELLOW)>>> Creating virtualenv...$(RESET)"; \
		python3 -m pip install --user virtualenv; \
		python3 -m virtualenv $(VENV); \
	fi
	@$(ECHO) "$(YELLOW)>>> Installing dependencies inside $(VENV)...$(RESET)"
	@$(PIP) install --upgrade pip
	@$(PIP) install -r requirements.txt
	@$(ECHO) "$(CYAN)>>> Installation complete.$(RESET)"


# ------------------------------------------------------------
#  run - Execute the main script
# ------------------------------------------------------------

run: install
	@$(ECHO) "$(YELLOW)>>> Running $(MAIN) $(CONFIG)...$(RESET)"
	@$(PYTHON) $(MAIN) $(CONFIG)

# ------------------------------------------------------------
#  debug - Run the main script in debug mode using Python’s built-in debugger
# ------------------------------------------------------------

debug:
	@$(ECHO) "$(YELLOW)>>> Launching $(MAIN) under pdb...$(RESET)"
	@$(PYTHON) -m pdb $(MAIN) $(CONFIG)

# ------------------------------------------------------------
#  clean -  Remove temporary files or caches
# ------------------------------------------------------------

clean:
	@$(ECHO) "$(YELLOW)>>> Cleaning pac-man.spec$(RESET)"
	@$(FIND) . -type f -name "pac-man.spec" -delete $(IGNORE)
	@$(ECHO) "$(YELLOW)>>> Cleaning pacman-release$(RESET)"
	@$(FIND) . -type d -name "pacman-release" -exec $(RM) {} + $(IGNORE)
	@$(ECHO) "$(YELLOW)>>> Cleaning highscores.json$(RESET)"
	@$(FIND) . -type f -name "highscores.json" -delete $(IGNORE)
	@$(ECHO) "$(YELLOW)>>> Cleaning __pycache__$(RESET)"
	@$(FIND) . -type d -name "__pycache__" -exec $(RM) {} + $(IGNORE)
	@$(ECHO) "$(YELLOW)>>> Cleaning *.pyc$(RESET)"
	@$(FIND) . -type f -name "*.pyc" -delete $(IGNORE)
	@$(ECHO) "$(YELLOW)>>> Cleaning *.pyo$(RESET)"
	@$(FIND) . -type f -name "*.pyo" -delete $(IGNORE)
	@$(ECHO) "$(YELLOW)>>> Cleaning .mypy_cache$(RESET)"
	@$(FIND) . -type d -name ".mypy_cache" -exec $(RM) {} + $(IGNORE)
	@$(ECHO) "$(YELLOW)>>> Cleaning .ruff_cache$(RESET)"
	@$(FIND) . -type d -name ".ruff_cache" -exec $(RM) {} + $(IGNORE)
	@$(ECHO) "$(YELLOW)>>> Cleaning .pytest_cache$(RESET)"
	@$(FIND) . -type d -name ".pytest_cache" -exec $(RM) {} + $(IGNORE)
	@$(ECHO) "$(YELLOW)>>> Cleaning *.egg-info$(RESET)"
	@$(FIND) . -type d -name "*.egg-info" -exec $(RM) {} + $(IGNORE)
	@$(ECHO) "$(YELLOW)>>> Cleaning venv$(RESET)"
	@$(RM) $(VENV)
	@$(ECHO) "$(CYAN)>>> Done.$(RESET)"

# ------------------------------------------------------------
#  lint - standard type-checking and style enforcement
# ------------------------------------------------------------

lint:
	@$(ECHO) "$(YELLOW)>>> Running flake8...$(RESET)"
	@$(FLAKE8) . $(EXCLUDE) $(IGNORE)
	@$(ECHO) "$(YELLOW)>>> Running mypy (standard)...$(RESET)"
	@$(MYPY) . \
	    --warn-return-any \
	    --warn-unused-ignores \
	    --ignore-missing-imports \
	    --disallow-untyped-defs \
	    --check-untyped-defs

# ------------------------------------------------------------
#  lint-strict - maximum mypy strictness
# ------------------------------------------------------------

lint-strict:
	@$(ECHO) "$(YELLOW)>>> Running flake8...$(RESET)"
	@$(FLAKE8) . $(EXCLUDE) $(IGNORE)
	@$(ECHO) "$(YELLOW)>>> Running mypy (strict)...$(RESET)"
	@$(MYPY) . --strict

# ------------------------------------------------------------
#  package - Build package for Itch.io
# ------------------------------------------------------------

package:
	@$(ECHO) "$(YELLOW)>>> Building standalone executable...$(RESET)"
	@$(PYINST) $(MAIN) \
		--paths src \
		--add-data "assets:assets" \
		--add-data "config/config.json:config" \
		--add-data "config/config.json:." \
		--hidden-import game_engine \
		--hidden-import mazegenerator \
		--collect-all mazegenerator
	@$(ECHO) "$(YELLOW)>>> Preparing release folder...$(RESET)"
	@$(MKDIR) -p $(RELEASE)
	@$(CP) $(DIST)/pac-man $(RELEASE)
	@$(CP) $(CONFIG) $(RELEASE)
	@$(MKDIR) -p $(RELEASE)assets
	@$(CP) -r assets $(RELEASE)
	@$(ECHO) "$(YELLOW)>>> Compressing build...$(RESET)"
	@tar -czvf $(TAR) -C $(RELEASE) .
	@$(ECHO) "$(YELLOW)>>> Cleaning up...$(RESET)"
	@$(RM) build/ $(DIST) $(RELEASE)
	@$(ECHO) "$(CYAN)>>> Build complete: $(TAR) ready for Itch.io.$(RESET)"
