# Free media kit
- Public preview: /media-kit-maker (no login, no API call). Continue with a free account transfers the optional draft within the same browser session.
- Private editor: /dashboard/media-kit. Profile fields are prefilled, but the login email is never automatically included. Select which connected snapshots to include; manual figures are labelled self-reported. Rates are creator-provided.
- Three themes, live preview, editable offerings and links, saved private draft, delete draft, and browser Print / Save as PDF. This is browser-generated PDF output, not a server conversion service. Review the print preview and choose Save as PDF.
- No AI token cost, no additional social provider calls, no PDF API fee. Public publishing and shareable URLs are intentionally not part of this first feature.
- Apply alembic upgrade head before running the updated backend. Rebuild frontend and test both signup and existing login.
- Regression tests: backend pytest and frontend node --test tests/*.test.js.
