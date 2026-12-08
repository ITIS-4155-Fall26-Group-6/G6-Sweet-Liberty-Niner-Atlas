# How To Test Backend (as of 9/26)

### Command Line (pip) Installs
* FastAPI
* uvicorn
* SQLAlchemy
* Pydantic
* PyMySQL
* PyJWT
* Requests

```
pip install fastapi uvicorn sqlalchemy pydantic pymysql PyJWT requests geopy
```

# VSCode Steps

After you've installed everything, simply launch a terminal in VSCode and run ```uvicorn main:app --reload```; everything should start up.

### The Backend currently can:
* Create an Account
* Find an account by username
* Login + Credential Check
* Import Canvas calendar events from an HTTPS Calendar Feed (ICS) URL. Sign in, open the Calendar page, choose **Import Canvas Calendar**, then paste the Calendar Feed URL found in Canvas under Calendar.

## Canvas calendar import notes

The browser sends the feed URL and its IANA timezone to the authenticated
`POST /calendar/import` endpoint. The backend downloads the feed (so the
browser does not need direct Canvas access), parses its `VEVENT`s, and saves
them as the signed-in user's existing `Calendar_Object` records. Successfully
imported feed URLs are also saved per user. On calendar page load, saved feeds
are reloaded and newly added events appear automatically. Use **Unsync Feeds**
in the import dialog to stop future reloads; this does not remove events that
were already imported.
- Deleting a calendar event records its name and start time for that user.
  Future Canvas imports skip matching events so they are not restored on the
  next calendar page load.

- Times with `TZID` or UTC (`Z`) are converted to the browser timezone. All-day
  dates remain local dates. This follows the existing model's naive
  `DateTime` convention; changing the app to store UTC requires a coordinated
  migration of existing events and display/edit behavior.
- Re-imports skip an event when the same user already has the same event name
  and start time. Canvas does not provide an external event ID in the current
  model, so an edited event may be imported as a new one.
- For safety, only public HTTPS feed URLs are allowed. Redirect destinations
  are checked too. Downloads are limited to 2 MiB, and imports to 1,000 events.
  A feed URL contains private calendar access; do not share it or write it to
  logs.
- The response reports `imported` and `skipped` counts. Validation/fetch
  failures include a readable `detail` message shown in the import dialog.

### Troubleshooting

1. **Sign-in/authorization error:** sign in again, then retry; this endpoint
   requires the same bearer token as the rest of the user's calendar.
2. **URL validation error:** copy the Calendar Feed URL directly from Canvas.
   It must use HTTPS and resolve to a public host.
3. **Download error:** confirm the copied feed still works in Canvas and retry.
   The backend terminal reports server-side exceptions; the dialog shows the
   API's error detail.
4. **Invalid calendar/no events:** confirm Canvas returned an `.ics` feed, not
   an HTML sign-in page, and that it contains events with a title and start
   time.
5. **Wrong displayed time:** check the browser's timezone. The frontend sends
   it on each import; the backend converts feed times into that timezone.
6. **Nothing newly added:** the feed's events may all match existing event
   names and start times and have been counted as skipped duplicates.

To test the functions, I suggest watching [this video](https://www.youtube.com/watch?v=zzOwU41UjTM&t=878s) and skipping to the part where he's accessing the FastAPI server.
