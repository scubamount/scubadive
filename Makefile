LINK_TARGETS := build app cli install package windows check-plan check-blood
.PHONY: $(LINK_TARGETS) link-targets test compile wiki wiki-check site site-check check

# Share one dependency graph when building, checking and packaging together.
$(LINK_TARGETS): link-targets

link-targets:
	$(MAKE) -C blood $(or $(filter $(LINK_TARGETS),$(MAKECMDGOALS)),build)

test:
	python3 -m pytest scubadive/tests -q

compile:
	python3 -m compileall -q scubadive

wiki:
	python3 tools/build_wiki.py

wiki-check:
	python3 tools/build_wiki.py --check

site:
	python3 tools/build_site.py

site-check:
	python3 tools/build_site.py --check

check: test compile wiki-check site-check
