# Build 1.1 — Screenshot review fixes

- Decoded Booking.com property type IDs into human-readable labels (for example, 204 → Hotel, 206 → Resort, 220 → Holiday Home).
- Preserved raw property values in `Property_Type_Original` and numeric Booking.com IDs in `Property_Type_Code`.
- Fixed attraction cards so blank quality notes are not displayed as the literal text `nan`.
- Fixed singular/plural visit-duration labels (1 hour / 2 hours).
- Added a fallback label for missing best-visit-time values.

The original historical-source limitations remain unchanged.
