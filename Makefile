PY ?= python3
BASE ?=

.PHONY: help validate sync matrix package new-skill new-plugin test-tools check

help:
	@echo "make validate            check every plugin and skill (BASE=origin/main also checks versions were raised)"
	@echo "make sync                copy shared/ files into the skills that list them"
	@echo "make matrix              regenerate TRIGGER_MATRIX.md and .claude-plugin/marketplace.json"
	@echo "make package             build upload zips in dist/plugins/"
	@echo "make new-plugin NAME=x   scaffold a plugin"
	@echo "make new-skill NAME=x PLUGIN=y   scaffold a skill in a plugin"
	@echo "make test-tools          test the scripts against tools/fixtures/"
	@echo "make check               everything CI runs"

validate:
	$(PY) tools/validate.py $(if $(BASE),--base $(BASE),)

sync:
	$(PY) tools/sync_shared.py

matrix:
	$(PY) tools/build_matrix.py

package: sync validate
	$(PY) tools/package.py

new-plugin:
	@test -n "$(NAME)" || (echo "usage: make new-plugin NAME=plugin-name" && exit 1)
	$(PY) tools/new_plugin.py $(NAME)

new-skill:
	@test -n "$(NAME)" -a -n "$(PLUGIN)" || (echo "usage: make new-skill NAME=skill-name PLUGIN=plugin-name" && exit 1)
	$(PY) tools/new_skill.py $(NAME) --plugin $(PLUGIN)

test-tools:
	$(PY) -m unittest discover -s tools -p 'test_*.py' -v

check: test-tools validate
	$(PY) tools/build_matrix.py --check
