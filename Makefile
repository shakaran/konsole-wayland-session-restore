PREFIX ?= $(HOME)/.local
BINDIR ?= $(PREFIX)/bin
SYSTEMD_USER_DIR ?= $(HOME)/.config/systemd/user

.PHONY: install uninstall test lint status deb

install:
	./install.sh

uninstall:
	./uninstall.sh

test:
	pytest -v

lint:
	ruff check konsole-save konsole-load konsole-tab-init tests/
	bash -n install.sh uninstall.sh konsole-session-picker packaging/build-deb.sh

status:
	$(BINDIR)/konsole-load --status

deb:
	./packaging/build-deb.sh $(VERSION)
