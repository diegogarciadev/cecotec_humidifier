# Before publishing

- Confirm GitHub codeowner is `@diegogarciadev` (change if actual GitHub account differs).
- Verify the supported Bluetooth name patterns and translations in the actual repository.
- Review `config_flow.py` confirmation screen in the installed Home Assistant version.
- Confirm `strings.json` and `translations/es.json` contain `config.step.discovery_confirm` and abort reasons `bluetooth_only`, `not_supported`, `already_configured` as needed.
- Run `python3 -m unittest discover -s tests -v`, HACS validation, and hassfest.
- Check `brand/icon.png` appearance and licensing suitability; it is generated artwork, not an official brand logo.
- Confirm repo Issues enabled, add description/topics and README screenshots for catalog submission.
- Check repository contains only one integration directory, with no `venv/` or secrets committed.
- Consider a version bump and tagged GitHub release after validation; current manifest retains 1.0.4 intentionally.
- Note that this bundle contains proposed replacement files only, not the entire integration.
