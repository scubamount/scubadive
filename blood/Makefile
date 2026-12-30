APP := build/Scubadive-Link.app
BIN := $(APP)/Contents/MacOS
BLOOD ?= blood

PREFIX ?= $(HOME)
WINDOWS_OUT ?= build/windows
ARCHIVE := build/Scubadive-Link-macos-arm64.zip
COMMON := Makefile workspace.blood package.lock link/package.blood $(wildcard link/src/*.blood)

.PHONY: build app cli install package windows check check-blood check-plan test compare packages

build: app

# Blood validates the whole workspace, even for commands that do not import UI.
build/link build/ScubadiveLink build/plan check: | packages

packages:
	$(BLOOD) pkg fetch

app: $(APP)/Contents/_CodeSignature/CodeResources
	codesign --verify --deep --strict $(APP)

$(APP)/Contents/_CodeSignature/CodeResources: build/link build/ScubadiveLink Info.plist
	mkdir -p $(BIN)
	cp Info.plist $(APP)/Contents/
	cp build/link build/ScubadiveLink $(BIN)/
	codesign --force --sign - $(BIN)/link
	codesign --force --sign - $(APP)

# Blood keeps an identical cached executable's old mtime. Mark successful
# builds current so Make does not rerun the compiler on every invocation.
build/ScubadiveLink: $(COMMON) preview/package.blood $(wildcard preview/src/*.blood)
	mkdir -p build
	$(BLOOD) build --release preview.main -o $@
	touch -c $@

cli: build/link

build/link: $(COMMON) $(foreach p,transport pair mac,$(p)/package.blood $(wildcard $(p)/src/*.blood))
	mkdir -p build
	$(BLOOD) build --release transport.main -o $@
	touch -c $@

install: app
	sh install.sh "$(DESTDIR)$(PREFIX)"

package: $(ARCHIVE)

$(ARCHIVE): $(APP)/Contents/_CodeSignature/CodeResources install.sh package.sh | app
	sh package.sh "$@"

windows:
	BLOOD="$(BLOOD)" sh build-windows.sh "$(WINDOWS_OUT)"

build/plan: $(COMMON) plan/package.blood plan/src/main.blood
	mkdir -p build
	$(BLOOD) build --release plan.main -o $@
	touch -c $@

build/inspect: Makefile windows/package.blood windows/workspace.blood $(wildcard windows/src/*.blood)
	mkdir -p build
	cd windows && $(BLOOD) build --release -o ../$@
	touch -c $@

check-plan: build/plan build/inspect
	sh tests/plan.sh "$(CURDIR)/build/plan" "$(CURDIR)/build/inspect"

check-blood: package build/inspect check test
	sh tests/package.sh "$(ARCHIVE)"

check:
	$(BLOOD) check transport.main
	$(BLOOD) check preview.main
	$(BLOOD) check plan.main
	$(BLOOD) lint link/src transport/src pair/src mac/src preview/src parity/src plan/src
	cd windows && $(BLOOD) check && $(BLOOD) lint
	cd join && $(BLOOD) check && $(BLOOD) lint

test: cli
	$(BLOOD) test --engine native link/src/*_tests.blood parity/src/main.blood
	$(BLOOD) test --engine native transport/src/*_tests.blood mac/src/*_tests.blood pair/src/*_tests.blood
	$(BLOOD) test --engine native preview/src/*_tests.blood
	cd windows && $(BLOOD) test --engine native src/policy_tests.blood
	cd join && $(BLOOD) test --engine native src/relay_tests.blood
	sh pair/tests/ping.sh
	python3 -B transport/tests/loopback.py

compare: cli
	@test -x "$(BUILD10)" || { echo 'Set BUILD10 to the original executable.' >&2; exit 2; }
	$(BLOOD) build --release parity.main -o build/parity
	build/parity "$(BUILD10)" "$(CURDIR)/build/link"
