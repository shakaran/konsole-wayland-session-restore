PREFIX ?= $(HOME)/.local
BINDIR ?= $(PREFIX)/bin
SYSTEMD_USER_DIR ?= $(HOME)/.config/systemd/user

.PHONY: install uninstall test lint status

install:
	./install.sh

uninstall:
	./uninstall.sh

test:
	pytest -v

lint:
	ruff check konsole-save konsole-load konsole-tab-init tests/
	bash -n install.sh uninstall.sh

status:
	$(BINDIR)/konsole-load --status
