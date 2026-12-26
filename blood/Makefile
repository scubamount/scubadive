APP := build/Scubadive-Link.app
BIN := $(APP)/Contents/MacOS
BLOOD ?= blood

.PHONY: app cli check test compare

app: cli
	mkdir -p $(BIN)
	cp Info.plist $(APP)/Contents/
	cp build/link $(BIN)/link
	$(BLOOD) build --release preview.main -o $(BIN)/ScubadiveLink
	codesign --force --sign - $(BIN)/link
	codesign --force --sign - $(APP)
	codesign --verify --deep --strict $(APP)

cli:
	mkdir -p build
	$(BLOOD) build --release transport.main -o build/link

check:
	$(BLOOD) check transport.main
	$(BLOOD) check preview.main
	$(BLOOD) lint link/src transport/src pair/src mac/src preview/src parity/src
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
