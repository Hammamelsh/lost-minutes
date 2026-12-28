# Backlog

Ideas worth keeping, in priority order, with the reason each is not being built yet. Nothing
here is implemented. The point of this file is to stop good ideas becoming scope creep.

## 1. Real live capture against BODS  — blocked on a credential
Everything is built and tested with fixtures. One registered key turns it on. Until a real
capture has run, no claim about live operation is made anywhere in the interface.

## 2. Somewhere to run the collector — needs a decision
The pipeline is a single local process. To be useful to a passenger it has to run while the
owner's laptop is closed, and the published objects have to be served from a host that is
not GitHub. Options and trade-offs belong in one decision, not in drip-fed infrastructure.
Not started: no paid service should be provisioned before the cost is written down.

## 3. Validated route and stop relationships — the gate for every measurement
Needed before ETAs, nearby stops, approaching-bus claims, headways or travel times can be
honest. Requires matching dated journeys to a timetable version and validating ordered route
geometry. Timetable storage with declared effective dates already exists; matching does not.

## 4. Corridor travel time with an interval, not a point estimate
Two fixed gates on one validated corridor, each crossing bracketed between consecutive
observations, published as a conservative interval with its uncertainty and coverage. Rejects
ambiguous loops, large gaps and unmatched directions. Depends on item 3.

## 5. Time–distance chart beside the map
Once route progress is validated, the geometry of the chart shows bunching and spreading
without a word of explanation. Depends on item 3.

## 6. Retention and storage budget for accumulating raw captures
Raw responses are a few megabytes each. Continuous collection needs a retention policy and a
recorded storage cost before it runs for weeks. Depends on item 2.

## 7. Alerting on freshness and volume
One notification channel fed by the existing run metadata: failed publication, stale source,
observed volume away from a baseline. Deliberately after item 2, because there is nothing to
alert on until collection runs unattended.

## 8. Smaller published state for mobile data
`replay.json` is 1.6 MB. The live state is small, but the archive replay is not. Worth
splitting per route, or serving a compact binary, once there is real traffic to measure.

## 9. Accessibility audit against a checklist
Contrast pairs were checked and touch targets are 44px, but no screen-reader pass, keyboard
trap audit or reduced-motion review against a formal checklist has been done.

## 10. Withhold the estimate while a bus's own reports show it standing — owner's decision
Reproduced on 21 September 2026: motion-3 (`standingHold: 0`) carried a standing route-15 bus
81–103 m past its report and snapped back 179 m, then forward 177 m. The `standingHold`
candidates (15/20/30 s) were scored against the fixed criteria in `docs/MOTION_MODEL.md` and do
not qualify (fewer backward snaps, more forward ones). The smallest safe change is an
*abstention*, not a model: when `speed.standingNow` is true (`lib/motion.ts`) and no hold is
configured, return the last report in observed mode with the reason "its last reports show it
standing", so the bus travels between its reports as any observed bus does and the estimate
resumes at the first moving report. Cost: one report's delay (about 20 s) after a stand. It is a
one-clause change plus a Node test and `motion.spec`'s standing check; measured with
`scripts/evaluate-frozen.mjs` it would count as abstention. Not done: the owner decides.

## 11. Run the archive import on the server once
The Operations view's two archive-replay rows read "not checked here" because the server never
published the replay it serves. One `pipeline.run import` with the collector paused (the refresh
unit's pattern) would make them checkable. Needs the 11-snapshot download on the server.

## 12. Small operational follow-ups from 21 September
- `pipeline.shapes build`: record the lines requested in the run note and the index, and flush
  the per-pattern log line (`print(..., flush=True)`), so a batch that fails part-way is visible.
- `deploy/publish.sh` and the refresh: print the served catalogue's `generatedAt` and service
  count beside the local one's after each.
- "reports too far from the routed road" is now the largest geometry gap (121 vehicles on one
  publication, BNSM 192's main patterns at 100–120 m): a per-line look at whether the router's
  road or the matcher's reports are wrong.

## 13. Build the road shapes where the catalogue is built
The server's nightly catalogue outgrows the locally built shape index (30 patterns without an
entry on 22 September, 16 the day before). A `shapes build` on the server after the refresh, on the
server's own reports, with the same acceptance rule. Router load and memory to be measured first.

## 14. Departure lists per pattern in the catalogue
The board can name a timetabled next departure only from a matched bus. Publishing each pattern's
journey departure times (TransXChange `DepartureTime`, already parsed) would let the board list
the next timetabled departures at any stop — gated, as now, on the schedule anchor being verified
for that pattern, which today is outbound 15 only.

## 15. NextBuses by TransportAPI: an evaluation that needs a key
Free tier 30 requests a day (JSON, `expected_departure_time` and `source` per departure), which is
enough for a quota-aware evaluation at Hillingdon Road both ways and a few other stops, not for a
live board. Needs an account and its `app_id`/`app_key` on the server (never in the browser), a
server-side cache and a bounded budget. Pricing above the free tier could not be verified (the
plans page 404s). Owner's decision.

## 16. A bottom sheet on the phone — **built on 22 September 2026**
Done: three heights (handle, half, nearly full), a drag and a button, the map's controls kept
clear, and the handle as the panel's title. `docs/MILESTONE_2026-09-22_WORKSPACE.md`.

## 17. Score movement per route on the server, nightly
As the arrival evaluation already runs nightly on the server's snapshot, score the frozen motion
model per route on its own captures against the fixed criteria, and publish the result the page
gates on. Coverage would then keep itself current instead of waiting for a manual export.

## 18. Every bus on the map with no stop chosen
The home map draws the buses of the route being browsed, so the map and the list say the same
thing. A newcomer might rather see the whole fleet moving, which is the strongest thing this
project has to show. It needs a rule for what the panel then lists, a measurement of the cost of
drawing 400–600 markers on a phone, and a way to keep tapping a bus meaningful. Not started.

## 19. A type scale in rem, so a browser's larger-text setting works
The interface's type is in pixels, so a reader who enlarges text in their browser's settings gets
nothing; only page zoom works. Moving the scale to rem touches every component and needs its own
pass at every viewport. Not started.

## 20. Alternatives that name the same route three times
When a chosen bus starts another journey the panel offers other buses as "Follow 192 to Piccadilly
Gardens instead", once per vehicle, so the same words can appear three times in a row (seen on the
served site, 22 September 2026). They are different vehicles; the label does not say so. It needs a
line that tells them apart — how far off each is, or how long ago it reported — and probably a cap.
Not started.

## 21. A 256 placed on the wrong pattern, and then on none
Reproduced from the retained captures of 22 September 2026 (`pipeline.replay_publications`). On its
first publication as a 256 outbound to Towns Gate, MF74NNL was matched to
`BNML:256:outbound:cde495c44d`, whose destination display is Stretford Mall, while
`BNML:256:outbound:7d555419a1` is the Towns Gate pattern and the feed's own `DestinationName` said
Towns Gate; from 20:37 the match became `too_far_from_pattern` and stayed there for the rest of the
run. Neither pattern has an accepted road, so nothing was drawn on a wrong road, but a match that
disagrees with the operator's own destination is worth tracing: either the destination is not being
used to separate the two, or the Towns Gate pattern does not reach where the bus actually goes.
Trace it with `pipeline.assess_matching --at` on that window. Not started.

## 22. Live departure minutes, if the owner decides to pay for them
`docs/DEPARTURE_DATA.md` has the research: NextBuses (now TransportAPI) is the only practical
source for Manchester, at £5 a month plus a £10 setup fee for 300 requests a day, with caching and
public display explicitly permitted. The scheduled board shipped on 23 September 2026 needs no
provider; a live one needs an account, a key on the server and a request budget enforced in our own
code. §4 of that document is the serving design. **Waiting on the owner's decision; nothing is
built, nothing is paid for.**

## 23. Leaving the front view can leave the map a few degrees off flat — fixed 24 September 2026
Found on 23 September 2026 by a check that had been passing by luck. Leaving the ride asks for a
fit that returns the map to flat, and `fitBounds` works its camera out from the bounds without
carrying a pitch, so whenever two or more things were framed the map kept the ride's tilt —
measured 2 of 3 runs on a phone at **21.2° and 35.9°**, on that build *and on its parent*, so it
predates this milestone. The fit now eases to a camera from `cameraForBounds`, which does carry the
pitch, and the ride's heading is no longer applied in the frame or two after the ride ends while
`input.view` is still stale. Together those take the residue to **0.6–3.0°**, with one run of four
still at 24.9°.

What is left is specific: it needs about four seconds *in the front view* before leaving. Leaving
after about a second returns to flat every time, and leaving the outside view returns to flat
immediately (3 runs of 3, `outputs/probes/repro/exit-pitch.mjs`). So it is an ease interrupted by
something the front view's own per-frame camera leaves behind, not the fit. `ride.spec.mjs`'s
"leaving the ride returns the map to flat" holds the assertion at full strength and names this
entry; it is a red line that describes an open defect, not a flake. Not fixed.

**24 September 2026:** on the build that plays a bus's reports back on a clock (`PLAYBACK`), the
same sequence — a standing bus, Ride along, Front view for 3.8 s, Exit — returned to flat within
300–400 ms in **13 of 13 runs** on the phone profile (`docs/MILESTONE_2026-09-23_SHEET_PACING_DISCOVERY.md`
§7), and the full-strength check passed. A plausible cause is that a standing bus no longer asks
for a frame every tick once its clock has reached its newest report, so the front view's per-frame
camera is not still being set after Exit; that is not proved. Kept open as *not reproduced on this
build*; the physical-device checklist keeps its item.

**24 September 2026, midday — reproduced again, and measured across builds.** The finished-flow
pass (milestone §8) saw the check fail once in a focused run (19.8°), so it was repeated: 1 of 6,
then on the next build 5 of 10 (residues 5.2°, 8°, 17°, 43.9°, 69.1°). A probe that patches
MapLibre's camera methods in the page and logs every call after Exit
(`outputs/probes/milestone/exit-cam.mjs`, git-ignored) returned to flat in **32 of 32** runs on the
same build — serial, three pages at once, with tracing on — and showed the exit sequence in full:
the Exit tap's own pointer-up starts a fast "return to bus" glide (the map container's handler,
which finishes an entering or returning glide on a tap) a millisecond before React processes the
click; the view effect eases to flat; the ride effect stops the camera, resizes (MapLibre's
`resize` stops the camera again when it is not moving), clears the padding, sets the pitch limit
and starts the fit's ease to pitch 0; MapLibre's own ResizeObserver resizes once more while that
ease runs. Under the test runner (`workers: 1`, serial) the same build then failed 1 of 10, and the
**previously deployed build 103e4a8, rebuilt and run back to back under the same runner, failed
4 of 10** (58.1°, 67.5°, 67.5°, 27.8°). So the residue predates this pass and is not made worse
by it; it appears under `playwright test` and not under a plain Playwright script on the same
build, which points at the runner's polling of the page (the `expect` attribute checks) rather
than at the camera code, and the mechanism is still not proved. The check keeps its full-strength
assertion. Next step, if it is taken up: a `data-camera-calls` diagnostic on the map (the last few
camera actions of our own code, tagged), read by the check on failure, so a failing run under the
runner says which call cut the ease short.

**24 September 2026, afternoon — found and fixed.** Two claims in the paragraph above are
withdrawn. The first camera call after Exit was *not* a return-to-bus glide; and the cause was *not*
the runner's polling. The failing check itself was copied with every MapLibre camera call and every
publication after Exit logged, and run under the runner on the deployed build
(`outputs/probes/milestone/exit-diagnose.spec.mjs` and its log, git-ignored). Every failing run had a
publication fetched within 400 ms of Exit (41, 166, 179, 397 ms); every passing run had none, or
one after 700 ms. In each failing run the call that stopped the hand-over's ease to flat was
`easeTo({center, duration: 450})` from the effect that brings the frame to a new report outside
it, made *while the map was moving* (at 68.4° and 44.9°). An ease by centre alone carries no pitch,
so the map kept whatever tilt it had reached — which is why the residue was anything from 5° to
69°. The earlier probe passed 32 of 32 only because its own five-second wait moved Exit away from
the ten-second poll. Landing a publication inside the hand-over on purpose failed 9 of 10.

The fix is in that effect alone (`components/city-map.tsx`): a new report never starts a camera
move while the camera is already moving — the move was asked for, whether the hand-over, a fit,
City's tilt or a gesture — and is judged once the camera is at rest (`moveend`); and on leaving the
ride it does not chase at all, because the hand-over's fit frames the bus. The same effect could
equally stop City's 0.9 s tilt partway (measured on the phone: 6–7° of 58°). Four checks in
`ride.spec.mjs` land a publication inside the camera move on purpose, so the case the poll hit by
chance is hit every time: leaving the front view and leaving the outside view, each on both
profiles (on the deployed build, all four failed); City's tilt on the phone (failed); and leaving
the front view under reduced motion, where there is no ease to interrupt and which checks the
hand-over itself. Each hand-over check asserts the ride off, flat and north up, the phone's
full-screen ride layout gone, the Ride along button back, and your stop and your bus on the map.
The original check keeps its assertion unchanged. On the final candidate (`2c00759`, deployed) the
full browser suite passed 358, 38 skipped by design, none failing, and on the served site the map was
flat after Exit with a publication landed in four of four runs (desktop and phone, with and without
reduced motion). Closed.

Not changed, and the same shape: *Follow on the map* in 2D or City re-centres on each new report
with an ease by centre and zoom, which a report landing during City's tilt could also cut short
while following. It is a separate path from leaving the ride and was left for its own fix.

## 24. More recorded rides, and one on an evaluated route
One recording is published (the 163 of 23 September 2026, on an accepted road, so the front view is
there but movement is reported positions). A ride on route 15, 250 or 256 would show estimated
movement; cutting one is one command from a reel of that window's captures
(`scripts/make-recorded-ride.mjs`). The index carries any number; the section lists them all, so
more than three or four would need a chooser.

## 25. The search's matches cover the map's view buttons while the keyboard is up
By design the matches lie over the map so the keyboard does not push them off screen, and the
layout probe reports the 2D, City and Fit journey buttons as covered while they are open (three
controls, down from eight before the sheet). Escape or a tap outside clears them. Left as is.

## 26. Street-level imagery in the front view — a decision
The owner asked for actual Manchester street visuals in the front view (24 September 2026).
Researched: **Mapillary** (CC BY-SA 4.0, good coverage in cities; the Graph API needs a client or
user token, and its documentation says a client token in a browser query string is "strongly
discouraged", so the honest design is a small server route on the Caddy host holding the token
and answering "the nearest image ahead of this point on this road" — the same pattern as the BODS
key; search calls are limited to 10,000 a minute per app); **Panoramax** (open, keyless STAC API,
CC BY-SA; the API returned five pictures for central Manchester and one for the wider area, so no
coverage to build on); **Google Street View Static** (paid per image). The design would show one
dated photo from the road ahead beside the front view, labelled with its date and contributor —
not live, not the bus's view. **Needs the owner to create a free Mapillary developer app and put
its token on the server**, like the BODS key; nothing is built until then.

## 27. The road ahead, lit, in the ride-along
With the drawn bus now on its checked road, the stretch of road ahead of it (the next few hundred
metres of the accepted shape) can be drawn as a soft lime ribbon under the ride, with the next
stop's name on it — a cue that this is *its* road, and part of the "wow" the owner asked for. Cheap:
the trail source already carries a per-frame line for the estimate; this is the same for the
observed playback's `buffer.roadS`. Not done in the pacing milestone so the pacing could be gated
on its own.

**24 September 2026, later: built.** `lm-road-ahead` draws the next 320 m of the checked road from
the drawn bus in the ride's outside view, only where the drawn bus is on that road (an estimate's
`s`, or a playback stretch measured onto it); the next three pattern stops are named on it outside
as well as in the front view. Two browser checks: the ribbon appears on entering the ride and goes
on leaving, and a bus with no checked road gets none.
`docs/MILESTONE_2026-09-23_SHEET_PACING_DISCOVERY.md` §8.

## 28. Buses that report every two or three minutes
The fleet check (`scripts/evaluate-fleet-playback.mjs`) lists 23 of 334 vehicle-journeys in the
evening reel drawn standing while their reports moved more than 150 m: almost all report 9–16
times in twenty minutes, so every pair is a silence over 45 s and is refused (a repositioning, said)
rather than travelled. Honest, but such a bus is a poor ride. Whether to travel a silence up to,
say, 90 s along a *checked* road (the road between two on-road reports is known, only the timing
is not) is a question for the drawing's rules, with the fleet check as the judge.

## 29. A quick drag during the ride's entrance glide can be read as a tap — classified and fixed, 25 September 2026

**Classified on evidence, not by re-runs.** Six passing re-runs said nothing about why it failed. With
the browser's CPU slowed six times (Chrome's own throttling) the check failed 3 of 3 on the deployed
build and passed 3 of 3 at normal speed: a product fault on a slow device, not a test race. The drag is
now known from the pointer itself (more than 6 px with one pointer down, outside the front view, where a
finger turns the head), and MapLibre's late report of the same drag is ignored by its event time, so it
can no longer cancel a Return to bus that follows — the second race the first attempt exposed. A pinch
still zooms and keeps following (a first version counted the pinch's moving finger as a drag; the phone's
pinch check caught it). `ride.spec`: the drag with the CPU slowed six times, then Return to bus to the
zoom-20 framing, both profiles; 12 of 12 in the reproduction. What follows is the original entry.

**26 September 2026: a third way to end short, fixed.** The gate on the phone profile ended "following" at
zoom 14.2 again. The glide itself had been stopped part way by a camera move the ride did not start,
MapLibre acting on its own. A stopped glide ends with "moveend" like an arrival, and was taken for one.
A key's pan during the glide reproduces it 6 of 6. A glide now counts as arrived only at its framing,
and a short one ends with a cut to the framing (`returnToBus()` in `components/city-map.tsx`). The new
check in `ride.spec` reproduces it. Still open: on the phone profile MapLibre sometimes holds a ride's
glide still for 1.1–1.8 s while reporting itself moving (seen on a bearing-less ride's entry and on a
return after a drag); the cut now ends those, but the cause is not known.

Seen twice in focused browser runs on 24 September 2026 (`ride.spec.mjs`, "a drag as the camera goes
to the bus ends the glide"), passing in isolation and in the full gates either side. The ride learns
that a pointer gesture was a drag from MapLibre's `dragstart`, which MapLibre fires on its next drawn
frame; during the entrance glide at street level a software-rendered frame can take longer than a
quick drag (the check's is 240 ms), the release arrives first, and the gesture is taken for a tap —
the ride finishes its glide to the bus instead of letting the passenger look around. Reading the drag
from the pointer's own movement fixed that and exposed a second race: MapLibre then processed the late
drag after the ride had gone to *exploring*, and Return to bus ended at zoom 14.9 rather than 20. The
change was withdrawn so the incident fix shipped alone. On a real phone the symptom is mild — a
glance-around at the very start of a ride is ignored — and a fix needs the late drag cancelled too.

## 30. "Off its checked road" said where a bus is drawn along it, at termini and on loops

Where two reports on a bus's road go backwards along it — a stand at a terminus, a loop route whose
start and end share a street — the road does not join them, so the stretch between them is drawn as
a straight line and the card says the bus is off its checked road, even where that line lies within a
few metres of the road. Measured on 25 September 2026 (`scripts/evaluate-fleet-playback.mjs`, the
off-road-label measure): 47 of 334 buses at some moment on the 22 September evening reel and 122 of
767 on the incident reel, down from 90 and 193 before the standing-bus fix. Traced on a 325 at its
terminus (reports 12–21 m off the road going back 20 m along it) and a loop whose road runs 3,730 m
from the same spot. Candidate: say "at its stand" or "moving between its reports" there rather than
"off its road", when both ends are on the road and the line keeps within the road's own tolerance.
Not started; it is wording and a rule, not a position fault.

## 31. Estimated movement in the ride jumps — done, with the owner's approval, 25 September 2026

The owner approved report-based playback for every ride on 25 September 2026. Every ride is drawn from
the bus's own reports however it is entered; the estimate stays on the map, labelled, where the
evaluation allows it; arrivals and their criteria are unchanged. `docs/MILESTONE_2026-09-25_ONE_RIDE.md`
has the account and the measurements. What follows is the original entry.


Found on 25 September 2026 by `scripts/evaluate-ride-offers.mjs`, which rides every bus Try Ride-along
would have offered, at every publication of two recorded reels, for three minutes at the site's 20 s
poll. The list put estimated-movement buses (routes 15, 250, 256) first, and their rides were clean
over those three minutes **3 of 159 and 4 of 219 times**: a stated repositioning in 119 and 120 of
them, a step over a bus length in one frame with nothing said in 40 and 58, no heading in 55 and 93.
Traced on a 250 inbound (MF74NNW, 22 September, 21:15): repositioned 230 m after 20 s and 181 m after
40 s, then eased 90–134 m corrections every 20 s. The estimate predicts from reports that reach a
phone 32–45 s old; every publication pulls it back hard. The same buses drawn between their own
reports, as every other bus on a checked road is, were clean 76 of 159 times, with 15 jumps. And the
front view's check that a 60 m correction to an estimate is absorbed smoothly fails 2 runs in 6 on
`5c00509`, `cd711a3` and `1a53e48` alike (the eye at 28–29 m/s): intermittent, and older than this work.

Try Ride-along no longer offers these buses. A passenger who chooses one at its stop and rides it still
gets the estimate. **Recommended:** in the ride, draw every bus between its own reports, and keep the
estimate for the map at a stop, where it stands nearer to now. The card would say "drawn about N s
behind" rather than "Estimated position". It restates the ride's estimated-movement checks
(`ride-offer.spec`, `motion.spec` and several in `ride.spec`). Not done without the owner's word,
because estimated movement was approved as a feature on 13 September 2026.

## 32. What still moves a ridden bus against the way it faces

Measured on 25 September 2026, late evening, by `scripts/evaluate-delay-rewind.mjs` over every bus in
two reels (11.7 million frames), after the re-anchoring and standing-goal fixes (`docs/RELEASE.md`,
top). None of it comes from the playback's rewind. Frames and metres in all, evening and incident reels:
- **The nose lagging round a tight bend at speed** (38 and 113 frames, 25.6 and 76.3 m): the bus goes
  forwards along its path and its facing turns at a bus's rate behind it (a 191 at 14 m/s round a
  roundabout). A faster turn allowance at speed, bounded by the camera's, would close most of it.
- **Eased corrections onto a changed path with a backward part** (4 and 9 corrections, the largest 3.8
  and 6.6 m): under a bus length, eased at about 10 m/s, and not said on the ride card, where only
  repositionings are said. Either say a correction over 8 m on the ride card, as the estimate's detail
  does, or hold a bus the new path puts behind until the path catches it up.
- **A hop at a joint between two stretches** (2 and 3 frames, up to 6.0 m, unsaid): a straight stretch
  ending at a report and a road stretch starting on the road beside it (a 23 at 15:33, two reports at one
  spot). The stretch that ends at the report should end where the next one starts.
- **Following reports that step back, no road** (1 and 20 frames, up to 0.7 m a frame): a 281's reports
  went back 6.5 m in 10 s and it followed them; the held-report rule applies only on a checked road.

Also still open from the one-ride milestone: the 25 sprints of 3–4 s after a stand (15 and 10 events)
and the heading lags pulling out of a stand (6 and 18).

## 33. Every bus on the map — built, 25 September 2026 (night)

The owner, riding the deployed `a63006b` from a bus link with no stop chosen, saw one bus on the whole
map: the map drew only the chosen bus's route (or, at a stop, that stop's board), each at its newest
report, stepping to the next every poll. Every phone already receives the whole publication (234 buses
on the served site that evening, 229 with a trail to play back), so nothing more is fetched.

Built (`lib/fleet.ts`, `components/city-map.tsx`): every bus in the publication is on the map, each
drawn from its own reports exactly as the chosen bus is (the same PLAYBACK, one drawing everywhere),
only those in view played back each tick, the rest standing at their newest report until they come
into view; the passenger's own buses (the stop's board, the route) drawn a size stronger than the rest;
route numbers from neighbourhood zooms; a tap on any of them chooses it, and the drawing is handed over
so the bus does not move when chosen (and handed back when it is not); from a street zoom their checked
roads are loaded, a few at a time; from the model's zoom the nearest twelve are 3D buses in a muted
livery, so in the ride the buses passing are buses; a mouse over one names it; the legend counts them;
under reduced motion every bus stands at its report. The fleet's tick is timed (`data-fleet-ms`) and its
state written (`data-fleet`). Verified in `tests/fleet.test.mjs` and `tests/browser/fleet.spec.mjs`;
the measurements are in `docs/RELEASE.md`.

Open: a real phone's frame rate and battery with a city of buses moving (SwiftShader measures the
JavaScript, not the GPU); the other buses' eased corrections are not said anywhere (the chosen bus's
card says its own); trails or route lines for the other buses (deliberately not drawn: their roads are
loaded only for movement); Metrolink is still not here.

**26 September 2026, afternoon: the other buses' repositionings are marked, and a journey change is no
longer a cut.** Two route-192 buses at the Piccadilly terminus stepped 54 m and 108 m in one frame on the
served site. The fleet had given each a new drawing when it started its next journey. The drawing is now
carried across, with the previous journey's reports in front of the new ones. Every repositioning of
another bus is drawn as a dashed trace for 6 s, and the hover tip says so. On two recorded reels the
cuts over 3 m in 100 ms went from 141 and 130, all unmarked, to 108 and 88, all but one marked; the one
left is a 6 m hop at a path joint (backlog 32). `docs/MILESTONE_2026-09-26_PREVIEW_AND_JUMPS.md` §1.

## 34. The view from above: what it needs, and what is open

Built 26 September 2026 (`docs/PHOTO_3D_RESEARCH.md`, `components/gods-eye.tsx`): Manchester as
photographic 3D (Google Photorealistic 3D Tiles, rendered by CesiumJS from this site's own copy) with
the map's own buses on it, opened from *Explore Manchester*, offered only where the server's
`config.json` carries a `photo3d` block. Checked against a sample tileset, never against the imagery.

Needs the owner: a Google Maps Platform key with billing (1,000 root tileset requests a month free,
then $6 per 1,000; one request per opening of the view; the daily quota is the bound), and an answer to
the terms' *no use with non-Google maps* question before the view goes public (`docs/PHOTO_3D_TERMS.md`).
Since 26 September 2026 the key alone opens only a password-protected preview; the public page needs
`LM_PHOTO3D_PUBLIC=1` too (`docs/PHOTO_3D_PREVIEW.md`). Built that afternoon and so no longer open:
failures said by cause (quota, refusal, no answer, failing tiles, an ended session), the closer and
higher follow, the imagery's age said apart from each report's, Google's logo, terms and privacy
notices, the frame's identity with the map's, and a harness for the first look
(`scripts/probes/above-imagery.mjs`). Then, in order:
- **Look at the imagery** at the two camera heights in the city centre, at Trafford Bar and in
  Stretford, and at the low follow: if the mesh reads poorly from 95 m up, raise the follow, and keep
  the map's street preview as the low view rather than force this one.
- **Buses on the roads, not in them**: the ground under each bus is measured against the mesh once a
  second; check the clamp on real tiles (bridges, the Mancunian Way, tunnels), and the box's heading
  against the road (the box is 12 m along its y axis, turned by the drawn heading).
- **A phone's frame rate and battery** with the tiles streaming: nothing here was measured on a GPU.
- **Network transfer** of the tiles per minute of following; and the renderer's 6 MB (1.5 MB gzipped)
  on first opening, which the service worker should cache by version.
- **From the ride**: a *From above* button in the ride's bar, so a ride can be switched to the view
  and back without leaving the bus; the map already hands the drawn frame over.
- **Stops and the road ahead** on the imagery: the chosen stop as a marker, the next stops named, as
  the outside ride has them.
- The 3D bus is a box; the map's stylised model (`public/models/lm-bus.json`) could be built as one
  Cesium entity of boxes for the chosen bus.

## 35. The front view's roads are half the width they are said to be — fixed 27 September 2026

Found 26 September 2026 while correcting a probe's metres. `components/city-map.tsx` converts metres to
pixels with `METRES_PER_PIXEL_Z0 = 156543.03 × cos(lat)`, the scale of a 256-pixel tile. MapLibre's world
is 512 pixels at zoom 0, so the true figure is half that. Every road class in the front view is drawn at
half the width `ROAD_METRES` names: a primary road meant as 9 m is 4.5 m.

**Fixed**, with the owner's permission: "my approval of the previous appearance was not a request to
preserve a calculation error". One function, `metresPerPixel` in `lib/scale.ts`, serves every caller,
the camera-eye diagnostic and the probes included. It is checked against what the map draws in
`fleet.spec`, to within 2%. The before-and-after frames, matched by the bus's place on the road, are in
`docs/MILESTONE_2026-09-27_ROADS_MEMORY_REASONS.md` §1.

## 36. Small things seen on the phone, left for now

Seen on 26 September 2026 reviewing the everyday screens at 390 px
(`outputs/probes/everyday-flows/after-preview/`):
- the sheet handle truncates "Stretford Mall (Stop A) · 2 coming" to "· 2…";
- the chosen bus's progress appears both in the card's sticky head and in the answer block below it;
- departure rows name the operator by its code ("BNML"), which means nothing to a passenger;
- in the front view, now that the kerb has its real width, its outer edge steps in by about 2.5 CSS px at
  one place on the fixture road (27 September 2026, `outputs/probes/front-view/roads-compare/`). It moves
  with the ground, and it is not a vector-tile edge or a change of road class. Most likely it is a joint
  between two OpenStreetMap features of the road; the cause is not established.

## 37. A phone on its side at 667 px: controls over controls

Seen on 27 September 2026 while checking the map's credit on its side: at 667 × 375 (an iPhone SE) the
two-column layout leaves the map a 250 px column. There, the legend chips ("Suggested bus", "5 buses")
and Ride along overlap the tool column, and the ride-offer chip ("Reported positions · may pause ·
Front view") is cut short at the column's edge. The credit itself is clear of them (it takes two lines
there, with the foot a line higher), and 740 px and wider are clear. Not changed: it is the layout of
the whole column, not the credit.

## 37a. A journey with a change: what is left open (28 September 2026)

- Two changes are not planned; journeys needing an operator not held are not found (said so).
- The transfer allowance (2 min; 7 with *More time to change*) is a stated default, not measured.
- Accessibility of a change (crossings, steps, a station's layout) is not in the data and is said to
  be unknown.
- The card's rows are the timetable's; a tracked first bus's own lateness is not used to shift its
  arrival, because no per-bus timetabled time is trusted where the clock is unverified (574 of 576
  patterns). A verified clock with a bound bus could offer "running about N min late": an evaluation
  first, never a release by default.
- ~~Direct buses in the list carry no time~~ — done the same afternoon: timed from the boards, every
  bus between the two stops, ordered by arrival with the last walk; one pair of stops per pattern, so
  no variant is lost before timing (`docs/MILESTONE_2026-09-28_RELIABILITY.md`).
- **The connection search keeps one first bus per pair of services before timing.** Keyed per pattern
  it would find a further first-bus variant in 22 of 393 sampled pairs of places, and narrow the
  services among the timed candidates in 26: a trade-off, left as it is until the candidates are
  chosen some other way than by distance.
- **Beyond the 48 connections timed**, 1–2 of 194 sampled pairs of places still had a sooner one
  (`scripts/audit-planner-candidates.mjs --cut 48`). The cut was 8 until 28 September (34–48 of 194).
- **An overshoot is not refused**: a first bus carried past the destination and a second bringing the
  passenger back (Piccadilly Gardens → Withington Golf Club: the 103 to Moor End, then the 43). Ranked
  by arrival it falls behind the direct buses and is folded beside them; a rule would refuse a second
  leg that heads back towards the first leg's route.
- ~~The list's times use the provisional walk~~ — done the same afternoon: the listed options' walks
  between stops are checked before the list is shown (up to 6 s, a second apart), and an answer after
  the choice is offered with *Use this*, never substituted.
- **The walks to the first stop and from the last are estimates** (the straight line × 1.3); a bus
  under 2 min after the walk is marked tight. Checking them would send the passenger's start to the
  router, which this page does only for the walk guide, on request.
- Watch both: see the milestone record.

## 38. A road shape's stop offsets are read by the pattern's stop index — fixed 28 September 2026 (evening)

`lib/arrival.ts` read `track.stops[stopIndex]`; `makeTrack` drops the offsets a shape could not
place (and any at or beyond its length), so from the first missing stop on, the index named the
wrong stop. Found 28 September 2026 while drawing a journey's legs; the legs measure their stops onto
the road instead.

**The same fault was in the evaluation pipeline, and it mattered there.** A shape's offsets cover only
the stops inside the service area; inbound 15 starts 14 stops outside it, and `pipeline/passages.py`
read its 47 offsets as the pattern's stops 0–46. Every inbound passage was named after the stop 14
earlier, so the inbound arrival evaluation was invalid and the schedule anchor judged inbound 15's
timetable 15 minutes early: its timetabled times were withheld on it from 20 September, and the
planners said so to passengers on 28 September. Fixed on both
sides with one rule, the offsets put on the pattern's own indices and a road that does not line up
refused (`arrivalTrack` on the page, `placed_offsets` in the pipeline), and held by the parity check
on both route-15 patterns (`docs/MILESTONE_2026-09-28_ARRIVAL_PILOT.md`, sections 1 and 6).

**Replaced the same night by an explicit mapping** (`docs/STOP_MAPPING.md`): each shape names every stop it
was built through by its index, code and offset (version 2), recovered for the 560 published shapes from
their stored routing requests and checked against their geometry (all 15,960 stops within 15.7 m). No
reader infers from list position or from today's stop list any more; old and new files are refused rather
than mixed.

## 39. The nightly rebuild's memory peak is growing with the warehouse — fixed 29 September 2026

**Measured and fixed.** Sampled by phase on the server's own inputs, the peak was DuckDB's buffer pool
filled to its 1 GB limit by the scan of every observation for the services seen, and held through the
build: 1,107–1,117 MB resident. At `LM_DB_MEMORY_LIMIT=512MB` the same inputs peak at 654 MB and build a
byte-identical catalogue, 5 s sooner; capping glibc's arenas made no difference. The unit's ceiling is
unchanged, and the peak no longer grows with the warehouse. Each step's resident peak is now recorded and
shown in Operations beside the unit's total, which counts page cache
(`docs/MILESTONE_2026-09-29_CORRECTIONS.md` §4).

**The first scheduled run on it (29 September):** no OOM event in its journal. Its largest single process, the
timetable build, peaked at 599 MB resident. The whole job, with the page cache the 1.15 GB warehouse copy
filled, reached its 1,500 MB ceiling; the kernel takes that cache back first. The 599 MB is one process, not the
job's use.

How much the job waited on memory then is unknown: a unit's counters go with its cgroup. From 30 September
each run records them (`memory.events`, `memory.pressure`), and Operations says both figures by name
(`docs/MILESTONE_2026-09-29_CLOSEOUT.md` §3). Kept below for the record:


The server's journal gives the rebuild of 27 September a **1.4G memory peak** over 4 min 12 s, against
the unit's `MemoryMax=1500M` (systemd's figure for the unit's cgroup, which counts page cache: the
unit also copies the 0.9 GB warehouse for the evaluation). The rebuild's own resident peak, measured
here on a copy of that warehouse with the server's settings (`LM_DB_MEMORY_LIMIT=1GB`, two threads,
`MALLOC_ARENA_MAX=2`), is **1.12 GB**; it was 853 MB on 18 September. Page cache is reclaimed before
the ceiling kills anything; resident memory is not, and it grows with the warehouse. A kill would fail
the rebuild safely (the last catalogue stays, Operations says so), but nightly. The likely costs are
the selection of observed services, which scans every observation, and the parse of 662 TransXChange
files; not yet separated. Measure them apart, and if it is the scan, keep a small table of observed
services the collector maintains. Until then read the peak after each run
(`journalctl -u lost-minutes-refresh | grep 'memory peak'`).

## 40. Arrival minutes: a display band and a criterion on predicted minutes — settled as a frozen protocol, 29 September 2026

**Settled differently from the step below:** the thresholds are kept and read on the exact moments a page
would show an estimate (`docs/ARRIVAL_DISPLAY_PROTOCOL.md`, protocol `display-1`, frozen before the first
confirmation day). On the revision days both directions fail (outbound 1.70/4.00 min; inbound coverage
2.1%). The confirmation, 29 September to 5 October, is collected nightly and read once; nothing is shown
without the owner's exact approval. What would change the outcome is a revised model or display, judged by
a new confirmation after it.

**Read once, 9 October 2026: both directions fail the confirmation** (`/data/arrival-release.json`, 03:15 UTC: the
window complete, nothing invalid or skipped). Outbound 15: median 1.75 min (95% 1.65–1.85), p80 4.15 (3.80–4.45),
coverage 83.1%, over both error thresholds. Inbound 15: median 1.20, p80 2.45, coverage 4.6% against 50%. This model is
finished; another needs a new version with its own window. Kept below for the record:


The release criteria are read by the actual minutes before a bus passed the stop, known only
afterwards; a page can choose what to show only by its own predicted minutes. On outbound 15's held-out
days (21–27 September) the criteria pass (median 1.20, p80 2.48 min) but the moments a page would show,
predicted 2–10 min, read median 1.57 and p80 3.79; predicted 2–5 min passes (1.20, 2.94). So the
outbound pilot was not enabled on 28 September. Choosing a band now would be choosing it on the
held-out days. To settle it: write down a display band and a criterion on predicted minutes, measured
as the page shows them (from the page's clock, the report some seconds old), and judge it only on
nights from 29 September; the nightly verdict already reports `shownBand`. Inbound 15, validly
evaluated from 28 September (entry 38), passes both ways (1.10 and 2.19; shown band 1.27 and 2.76) and
is withheld on the owner's instruction. `docs/MILESTONE_2026-09-28_ARRIVAL_PILOT.md`, sections 2–3.

## 41. A schedule anchor for a pattern whose first stops are outside the area

The anchor checks a timetable's clock at a pattern's first ten stops. Inbound 15's first fourteen are
outside the area we collect, so since the fix in entry 38 it is unchecked: its timetabled time is
withheld and the planner times it as an unchecked service. Read at its first ten *observed* stops it is
+2.61 min on 1,461 passages (21–27 September), inside the 3-minute tolerance, as outbound's are at its
first stops (+2.59). Whether that may count as the check is the owner's decision; it would show inbound
15's timetabled time at stops and in the planner's wording. `scripts/schedule-anchor.py`.

## 42. The nightly evaluation re-scores the whole warehouse every night, and grows toward its ceiling — solved 29 September 2026

**Solved:** the nightly unit now scores each complete day once, under the display protocol, from at most 14
days of extracted inputs, and keeps each day's per-journey histograms (the evidence a release needs, in
full); the server's anchor reads a 14-day window. The old full re-scoring is gone from the unit. Kept below:


`lost-minutes-arrival-eval` scores every day the warehouse holds, each night, and the release check
reads every night's stored errors. Measured here on the server's copy (resident memory, one process):
scoring 2 days 404 MB, 4 days 433 MB; the nightly run over 8 days 598 MB (684.5M for the unit's cgroup on
the server, 28 September). The nightly file adds about 1.5–2 MB of stored errors a day (four arrays a
direction since 28 September, for the criteria and the shown band); the release check reads 8 days in
96 MB. At roughly 20–26 MB more for each day of data, the unit's `MemoryMax=1500M` is reached in about six
weeks, early November 2026. A kill would fail the evaluation safely (nothing is released without an
approval) and Operations would show it, but nightly. Fix when next worked on: score only the days not
yet scored by the current model (the nightly file is already keyed by day and model), and store the
pooled errors compactly (a fine histogram per direction keeps the quantiles to 0.01 min). Until then,
Operations shows each night's peak against its ceiling.

## 43. Failures with DuckDB and heavy Python computation in one process: not reproduced, cause unresolved

**Seen (28 September 2026).** The display evaluation read a warehouse copy with DuckDB 1.5.5 on Python 3.14.4 and
scored in the same process. It failed at random in 4 of 17 runs: a float where a range iterator was expected,
"'float' object is not an iterator", `max` not found as a builtin, and a segmentation fault. With DuckDB never
loaded, 12 of 12 ran identically.

**Investigated (29 September; `docs/MILESTONE_2026-09-29_CLOSEOUT.md` §2).**
- **Not reproduced with the recovered code and the available fixed inputs; the cause is unresolved.** The
  warehouse snapshot the failures ran on is not available: the same file was rewritten later that evening.
- The recovered failing code, on the inputs still held and the same interpreter build and extension, ran in
  131 fresh-process trials across seven configurations without one failure or wrong result:
  - as it ran;
  - under the debug allocator;
  - with the CPUs saturated;
  - on DuckDB 1.5.6;
  - on Python 3.12.
- The results were byte-identical everywhere.
- DuckDB remains suspected, from one evening's runs (failures only with it loaded, 4 of 17 against 0 of 12), not
  shown to be the cause.

**Kept:** the evaluation's two processes (`scripts/extract-arrival-inputs.py`, `scripts/evaluate-arrival-display.py`
behind a guard). No dependency change, since there is no failure to verify one against.

**Still exposed:** the jobs that compute with DuckDB loaded (the collector, the rebuild, the passage audit, the
anchor). Their crashes are loud and recorded; a silent wrong value would not be caught, and none has been seen.

**Next:** run `scripts/probes/duckdb-inprocess.py` before any Python or DuckDB change, and again if a nightly job
ever fails without a cause.

## 44. A shared bus link sometimes says "Drawing the map…" for 25 s over a drawn map — fixed 29 September 2026

**The fault (28 September 2026, the served site, 390 px emulation, one route-42 bus by link).**
- **How often:** of 21 loads, 6 counted the map as painted at 26.9–27.1 s, one at 8.2 s, and 14 at 2.8–3.4 s.
- **Where the 26.9 s comes from:** "ready" at about 2.7 s, plus the 25 s fallback that stands in for MapLibre's
  first `idle`.
- **What the passenger saw meanwhile:** a pill saying the detailed map was slow, offering the simple map, over a
  map already drawn and working.
- **Stop links** painted in about 3 s every time.
- **What it was not:**
  - aborted tiles: the slow loads had none or two, like the fast ones;
  - slow requests: none took over 3 s;
  - this release: the map's code had not changed.
- **The cause:** `idle` also waits on every bus source and every label fade, and the fleet's buses update many
  times a second.

**Fixed** (`components/city-map.tsx`). The map now also counts as drawn at the first rendered frame at which all
of these hold, whatever the buses and labels are doing:
- the page's first framing has been made;
- the camera is at rest;
- the basemap's own tiles for that view are all in, with at least one arrived.

The failures and fallbacks are unchanged, and the diagnostics a check reads are written at that frame, as they
are at idle.

**A first version was wrong and was caught by the browser gate.** It counted the map as drawn by its basemap
alone, at the opening city view, before the page framed the chosen stop:
- two fleet checks read a camera still on its way and failed;
- on a slow network it would have taken away the note, and its offer of the simple map, while the stop's own
  tiles were still coming.

**Measured on the refined rule:**
- *Fixture, 120 moving buses in view:* drawn in 2.3–2.4 s, against 3.0–3.2 s at the first `idle`
  (`tests/browser/paint.spec.mjs`).
- *Map-start, access, paint and fleet specs:* 42 passed, 12 skipped by design.
- *Real data* (`scripts/probes/paint-compare.mjs`), two live bus links, 25 loads each way:

  | build | not drawn within 20 s | drawn in |
  |---|---|---|
  | served build | 3 of 25 | 2.1–2.8 s otherwise |
  | this build, fed the served site's own data | 0 of 25 | 1.2–2.1 s |

After the deploy the served count is in `docs/MILESTONE_2026-09-29_CORRECTIONS.md`.

## 45. The ride's bus hidden inside a building — first answer wrong (30 September), replaced by a rising camera

**Reported from the owner's phone, on the served site (`b507302`).** A screenshot on the night map:
- an X41 "to Arrival Stand" ridden near Victoria Station Approach and Long Millgate;
- "Front view · this bus is not placed" and "Last reported position · 60 s ago";
- the lime ring and the route number were drawn, but no bus inside the ring, only a sliver under a dark block.

The owner's words: "Bus is riding under buildings".

**The cause, measured in the map's own tiles** (`outputs/probes/x41/`, not in Git):
- *Where the camera stands.* The ride frames the bus at zoom 20 and pitch 60. At the phone's canvas height that
  puts the camera about 49 m behind the bus and 28 m up.
- *What was there.* On Victoria Station Approach, heading south-west, that point is inside or behind the 30 m
  station building for the last 40 m of the approach. The buildings came from the OpenFreeMap vector tiles
  themselves, decoded with rings classified by winding.
- *Why the ring and number still showed.* The bus's body is a fill-extrusion, and shares the depth test with the
  buildings, so a building in front of it hides it. Its ring and number are symbols, which are drawn over
  everything.
- *Why this bus.* A bus with no checked road (LNUD has no timetable here, so it is not placed) is drawn between
  its reports, and nothing keeps the camera out of buildings on any bus.

**Fixed** (`components/city-map.tsx`):
- *Detection.* While the body is shown (zoom 18 or more, tilted, outside view), the page asks MapLibre every
  250 ms, and whenever the camera comes to rest, whether a building is drawn over the bus's own ground point.
  The check is `queryRenderedFeatures` in a 6 px box on the building layer.
- *The fade.* While one is, every building fades to 0.3 opacity. The theme's own opacity (0.88 by day, 0.78 at
  night) returns once the bus has been clear for 800 ms, so the edge of a building does not flicker the city.
- *Drawing order.* The buses' bodies are now drawn beneath the building layer, so the faded building shows them.
  Opaque, the buildings hide what is behind them as before.
- *Why the whole layer.* OpenFreeMap's buildings carry no ids and are merged into multi-polygons, so a single
  building cannot be faded on its own.
- *The front view is unchanged:* its buildings stay at full opacity, and the bus's own body is hidden there.
- *Diagnostics:* `data-bus-occluded` and `data-buildings-opacity`.

**Verified** (`tests/browser/occlusion.spec.mjs`; FIXTURE publication, real basemap tiles and buildings). An X41
approaches B (53.48731, −2.24354) at heading 237°:

| check | before the fix (`b507302`) | after the fix |
|---|---|---|
| lime pixels of the body in a 40 px box at its ground point, day | 0 in all 4 runs | 190–200 desktop, 756–800 phone |
| the same, night map, switched while hidden | — | 178 desktop, 549 phone |
| a bus on the fixture's open road | not occluded | not occluded, theme opacity kept (0.88 / 0.78) |

The frames are in `outputs/probes/x41/frames/`:
- before, the whole map is the building's tint;
- after, the bus, Hunts Bank and the station's outline are readable through it.

**Not measured:** how often a real ride's camera stands in a building across the fleet. Emulation only; the
owner's phone is the check that matters.

**That answer was wrong, and the owner's phone showed it (30 September, `2347c6c`).** Two screenshots, a V1 on
Deansgate at night and an X43 by the Irwell by day, each with the bus visible and the city around it empty, and
"Doesn't look done to me…". Measured on the served site, the same live bus ridden on both builds at once:
- *The fade emptied the city.* With the served build every building was faded for 131 of 150 s on a live V1
  (and 93 of 120 s, and 44 of 120 s on an X43, in earlier rides).
- *Most of those fades were false.* MapLibre's query at the bus's own point finds any building drawn over that
  point: in front of the bus, beside it, or beyond it, since it does not test depth. On a V1 in plain view at
  Chapel Street it said "hidden" for 17 s (frame `outputs/probes/owner-0930/local-v1-night/t090.png`).
- *Nothing measured whether a building actually stood between the camera and the bus.*

**Replaced: the camera looks down over the buildings instead** (`lib/sightline.ts`, `components/city-map.tsx`).
- *What is measured.* Every 250 ms, the buildings drawn between the bus and the foot of the screen, with their
  heights and undersides. They are remembered while the bus is within 250 m of them, because once the camera has
  risen, a building behind it is off the screen.
- *The rule.* The front half of the bus, 3 m ahead of its centre, must be seen from 2 m up (its upper body and
  roof), along three lines: its centre and both its sides. Where such a line crosses a footprint, that building's
  nearest face and height give the steepest pitch that clears it, less 2°. A raised structure (a bridge or an
  overhang) that the line passes beneath hides nothing.
- *The camera.* It eases to that pitch at up to 45° a second, never steeper than 20°, and back to the ride's
  framing at 8° a second once the bus is past, so it does not bob at every corner. Return to bus frames at the
  same pitch.
- *The last resort.* The buildings fade only where no tilt can show the bus:
  - it stands inside a footprint that reaches down to the street (a covered stand, or a bus drawn inside a
    block), where the camera keeps the ride's framing, since no tilt helps;
  - or a building is too tall for the steepest view.

  This is decided by the geometry alone, never by the point query, and the fade lifts 800 ms after the bus is
  clear.
- *Unchanged:* the front view; the buses' bodies drawn beneath the building layer.
- *The camera's position* comes from MapLibre's public values (`cameraAt`, shared with `data-eye`), because the
  transform is not exposed at run time.
- *Diagnostics:* `data-ride-pitch-cap`, `data-sight-binding` (the face's distance, the building's height and a
  corner), `data-bus-inside-building`, `data-sight-obstacles`, `data-sight-ms` (0.7–1.1 ms a check at the median on
  live rides), `data-buildings-opacity`, `data-bus-occluded` (now: faded).

**The first version of the rise was wrong too, and the gate caught it.** It aimed at the bus's middle from 1.5 m
up.
- At the journey fixture's stop, Stretford Mall, a 5 m building stands 1.8 m behind the bus's centre: the bus's
  own rear end is against it.
- That sent the ride's camera to 24°, and `journey.spec`'s check of the ride's framing failed.
- A bus standing against a shop at a stop is common, and a camera diving to the top view at each one is no
  better than the fade. The target is now the front half, from 2 m up.
- A bus inside a block also no longer dives as it fades.

**Verified.**
- `tests/sightline.test.mjs` (10 cases, Node):
  - an open street constrains nothing;
  - a 30 m building 20 m behind the bus lowers the pitch just enough, and at that pitch it no longer asks;
  - buildings beside the road, beyond the camera, or ahead of the bus constrain nothing;
  - a low wall leaves the pitch as it was;
  - a camera inside a building is taken out of it;
  - a bus inside a footprint says so, and one in a courtyard does not;
  - a corner crossing only one side's sight line counts;
  - Stretford: the rear against a 5 m building leaves the camera at 50° or more;
  - aiming at the centre asks for more than aiming ahead;
  - a bridge the line passes under is neither around the bus nor in the way, and a lower deck in the line is
    climbed over.
- `tests/browser/occlusion.spec.mjs` (FIXTURE, the station's own tiles), 8 of 8 on both profiles, with
  `journey.spec`, 32 of 32. The share of a box along the bus in its own colours (lime body or pale roof) was first
  scored on saved frames: 5.7% with the bus hidden in the station on `b507302`, against 49–57% seen.

  | case | pitch | city | bus colours in its box |
  |---|---|---|---|
  | behind the station, day | 22.4–24.0° | solid (0.88) | 59–60% |
  | the same, night, the theme switched while risen | 24.2–25.1° | solid (0.78) | 50% |
  | inside the station's footprint | 60°, the framing kept | faded (0.3) | 45% |
  | an open road | 60° | solid | — |

- **Live, on real buses in the centre** (`scripts/probes/paired-ride.mjs`; frames in
  `outputs/probes/owner-0930/` and `outputs/probes/paired-ride/`, not in Git):
  - The same V1 on both builds at once for 150 s: served, the city faded 131 s; new, 0 s, the camera at 60°
    throughout (nothing stood between).
  - Three more on the final build, 120 s each:
    - a 10 standing 80 s at a stand by Shudehill, the camera at 42° over the building behind it, then back to 60°;
    - a 35 on Deansgate and a 143 on Oxford Street at the ride's framing for 109 and 101 s. Each was faded for
      about 36 s while it was drawn inside a block (reports arriving late, the bus repositioned 26–385 m); every
      warning on their cards was a repositioning.

**Left as it is:** a bus drawn inside a block. It is drawn between reports that arrive late, straight across the
block, and fading is the honest way to show that. The cure is in the drawing, not the camera.

## 46. Both nightly runs recorded as "by hand", and Operations calling both jobs overdue — fixed 30 September 2026

**Found** on 30 September, checking that night's scheduled runs. Both succeeded on their timers, and both were
recorded as `manual`; "last scheduled run" stayed on 29 September, so from 05:44 UTC (the rebuild) and 06:12 UTC
(the evaluation), 27 hours after the last run recorded as scheduled, the served Operations view marked both jobs
**overdue**, falsely. Judged with the page's own function on the served file at 14:36 UTC: `overdue: true` for
both.

**The cause: the check of `b507302` read a value that is stale by design.** That fix (29 September) had judged a
run the timer's only if the elapse systemd hands the service, `TRIGGER_TIMER_REALTIME_USEC`, fell in the ten
minutes before the run started, because a run started by hand had carried the timer's old elapse. On systemd 259
a timer's *later* firings carry the elapse **before** this one:

| run, 30 September | started (journal) | the timer's own `LastTriggerUSec` | elapse handed to the service | recorded |
|---|---|---|---|---|
| rebuild | 02:43:07.600 UTC | 02:43:07.388 UTC | 1790649865599264 = **29 Sept** 02:44:25.599 | manual |
| evaluation | 03:12:46.771 UTC | 03:12:46 UTC | 1790651522178785 = **29 Sept** 03:12:02.179 | manual |

The handed values were read from the services' `ActivationDetails` over D-Bus after the runs. Reproduced with
transient timers on the server, each running `date; env | grep TRIGGER`:
- a timer's **first** firing carries its own moment (an `OnActiveSec` timer, and a persistent calendar timer:
  43 ms and 27 ms before the shell's clock);
- a persistent calendar timer firing every minute: the first firing at 14:34:01.4 was handed 14:34:01.385; the
  **second**, at 14:35:01.9, was handed 14:34:01.385 again, the first's.

So the elapse in the environment can never tell a timer's second night from a run by hand the day after, and the
test written on 29 September ("the timer, as it fires") encoded the first firing only.

**Fixed** (`pipeline/jobs.py`): the timer itself is asked. Its `LastTriggerUSec` is the moment it last fired, which
a run by hand does not move, and `systemctl show --timestamp=unix` gives it to the service's own user without
privileges (verified as `lostminutes` on the server). A run is the timer's only if `TRIGGER_UNIT` names a timer and
that timer fired between 60 s after and 600 s before the run started. The environment's elapse decides only where
the timer cannot be asked, and `TRIGGER_UNIT` alone where there is no elapse either. What each judgement rested on
is now kept with the attempt (`triggerEvidence`: the unit, the elapse handed, when the timer last fired), because
this fault could not be traced from the record and took four probes on the server.
- `tests/test_jobs.py`: the 30 September case (yesterday's elapse handed, the timer fired now: `timer`; the same
  details thirteen hours on: `manual`; the timer unaskable: as before) and the reading of `LastTriggerUSec`.
  13 of 13; the full Python suite 187.

**The server's records of 30 September are not corrected.** The same correction as on 29 September (the timers'
own last-fired moments written into the two records under the lock, with a dated note) was refused by the
assistant's permission rule for writes on the server, and is left for the owner; the exact command is in the
release record. Until then, or until the next scheduled runs (1 October, about 02:43 and 03:12 UTC) record
themselves under the deployed fix and move "last scheduled run", Operations reads **overdue** on both jobs.

## 47. "No report for 62s · this bus has gone quiet" said of buses reporting every 20–30 s — fixed 30 September 2026

**From the owner's phone.** A V1 and an X43, ridden within the same minute (16:08 UTC), both said "No report for
62s · the feed is live, this bus has gone quiet".

**It was false.** The server's raw captures for 16:06:30–16:09:30 show the X43 the owner opened by link
(SK70BWF) and every V1 near Deansgate reporting every 20–30 s, none silent for more than 31 s. Reproduced on the
served site: on two live rides the warning stood for 60 and 83 of 120 s, from the first second.

**The cause: our own publication's delay, judged as the bus's silence.**
- `build_live` stamps a publication as it starts, and the file lands 23–25 s later (four cycles timed on the
  server: stamped 16:19:32, written 16:19:55; 16:20:00 at 16:20:25; 16:20:30 at 16:20:53; 16:20:57 at 16:21:22).
- A report is therefore 35–45 s old when the file reaches the site, and a phone asks every 10–20 s.
- A bus reporting normally therefore reads 40–75 s old on the page in the ordinary course. The card called a bus
  quiet as soon as that age left the 60 s "fresh" band.
- The age shown is true (it is measured against the server's clock). Only the judgement was wrong.

**Fixed** (`goneQuiet` in `lib/follow.ts`, used by the bus card):
- A bus has gone quiet only if its report was already more than 60 s old when the collector last read the feed
  (the publication's own `ageSeconds`), which no delay of ours or poll of the phone's can move.
- The seconds it says are still the report's true age now.
- `tests/follow.test.mjs` holds the owner's case: 15 s old at the read and 62 s old on the phone is not quiet.
  Buses silent at the read are, and a recording is never judged.
- Live, the same V1 ridden on both builds at once: the warning stood 99 of 150 s on the served build, 0 on the new.

**Not changed:** the other judgements from the same clock use the 150 s "stale" band, which the delay moves far
less (an old report, a faded marker, stop activity).

## 48. A publication takes 23–25 s to build, and it has doubled every position's age in a week — fixed 2 October 2026 (our publication); the browser's poll and the database load measured and left

**Measured on the server, 30 September 2026.** `build_live` (`pipeline/live.py`) takes its stamp as it starts; the
file is written 23–25 s later, in a cycle of about 30 s. The page ages every report correctly against the
server's clock, so nothing is misstated, but each position reaches a phone about 23 s later than it need.
- Where the time goes is not measured. Candidates are the match of about 700 buses to their patterns and the
  trails' queries.
- Profiling it means a copy of the 1.15 GB warehouse on this machine, which is a large download, for the owner to
  approve.
- A reduction of most of the 23 s would make the ride's "as it was about 30 s ago" nearer the reports' own
  lag.

**Measured again the same evening, and it is worse than a delay.** Two recordings of what a phone receives:

| recording | report's age when it reaches the page (median) | publication after its stamp (median) | repositionings in the drawing | buses drawn over 75 s behind |
|---|---|---|---|---|
| 22 September, evening (334 buses, 63 publications) | 24 s | 10 s | 42 | 0 |
| 30 September, night (302 buses, 31 publications) | **44 s** | **30 s** | **305** (216 of them "late") | **43** |

In eight days the publication has become about 20 s slower, while the warehouse passed 10.3 million observations.
Reports now reach a phone so late that the drawing cannot keep them at a bus's pace and repositions them, and the
false "gone quiet" of backlog 47 came from the same cause. Where the time goes is still not measured:
- the cheapest way to find out is a timing of each step of `build_live` in the collector's own log, which means
  restarting the collector (a pause of a few seconds) for the owner to approve;
- the alternative is a copy of the 1.15 GB warehouse here.

**Measured and fixed, 2 October 2026** (the owner approved a planned collector restart to time each stage).
- **How it was measured.** The collector writes one more line a cycle to its own journal, nothing stored or published
  (`pipeline/collect.py`, `pipeline/live.py`): each stage's wall time; the feed's own `ResponseTimestamp`; how old
  every report the payload brings for the first time already was when it reached us, counted by second; and when the
  file a phone reads was written. `scripts/stage-timings.py` summarises any window of it, pooled over reports. The
  browser's side is `scripts/probes/delivery.mjs`: one phone on the served site, a bus chosen as a passenger
  chooses one, each live.json received and the chosen bus's drawing read once a second; `scripts/delivery-summary.py`
  joins its receipts to the collector's write times. Clocks: the server's is 769 ms ahead of this machine's
  (±29 ms, over one held ssh connection), corrected.
- **Before** (REAL feed, 17:54–18:32 UTC, 72 cycles, 26,832 new reports; the feed carried 636–658 buses in the
  area a payload, as by day; today's daytime cycles, 09:00–17:00 UTC, ran 34.6 s at the median, 824 of them, the
  same as this window's 32.6 s):

  | where a report's age goes | median | p95 |
  |---|---|---|
  | upstream: its age when the feed answered | 11.2 s | 18.4 s |
  | the feed's answer to our receipt | 0.14 s | 0.29 s |
  | **ours: receipt to the file written** | **32.0 s** | **35.3 s** |
  | — of which the freshness measurements | 20.0 s | 22.2 s |
  | — of which the latest report per bus | 7.5 s | 8.5 s |
  | — of which the database load | 3.4 s | 4.2 s |
  | — of which the matching | 0.4 s | 0.6 s |
  | its age when the file was written | 43.0 s | 51.1 s |
  | the browser: the file written to the page's first receipt (38 publications) | 10.2 s | 18.4 s |
  | **its age on reaching the page** (13,386 reports) | **51.9 s** | **63.8 s** |

  **Most of the delay was ours, not upstream's.** Two statements read the whole history at every publication:
  `freshness.measure` took percentiles over every observation ever collected (12.8 million) for figures no screen
  shows, and the latest report per bus was ranked over the same. On a server whose database is held to 1 GB they
  were read from disk each time (the cgroup crossed its soft memory limit 45,823 times in 22 minutes); locally,
  over 1.4 million rows, the same statements took 0.6 and 0.2 s. A cycle took 32 s against a 20 s interval, so the
  feed was read every 33 s, not every 20.
- **The fix** (`1155e2f`): each statement reads its own window. The latest reports come from those received in the
  last 24 hours: a published report is at most 15 minutes old, so the buses published are exactly those of the
  whole history (a test holds them equal); what the window bounds is the count of expired positions withheld, now
  among those received in the last day, and the file's note says so. The freshness measurements cover the last
  hour, and each says its window ("the last 60 minutes: 112 responses, 17:35 to 18:35 UTC"). `ourCycleSeconds` was
  described as "request to … published"; it ends when the response is loaded, and its caveat now says so.
- **After** (REAL feed, 18:34–19:17 UTC, 131 cycles, 38,271 new reports, 630–651 buses in the area a payload):

  | | before | after |
  |---|---|---|
  | freshness measurements | 20.0 s | **0.13 s** |
  | latest report per bus | 7.5 s | **0.72 s** |
  | the whole publication | 28.5 s | **1.5 s** |
  | ours: receipt to the file written (median / p95 per cycle) | 32.0 / 35.3 s | **4.8 / 5.6 s** |
  | a report's age when the file was written (median / p95) | 43.0 / 51.1 s | **15.6 / 22.9 s** |
  | the feed read every | 32.6 s | **20.0 s**, as configured |
  | a new report's age on reaching the page (median / p95) | 51.9 / 63.8 s | **19.2 / 38.2 s** and **22.6 / 35.1 s** (two runs, 18,587 and 16,311 reports) |
  | the file written to the page's first receipt (median / p95) | 10.2 / 18.4 s (38) | 2.6 / 19.8 s (60) and 4.1 / 15.2 s (61): fixed per page by when it was opened, 0–20 s (below) |
  | the collector's CPU time per wall-clock second (whole run; 2 vCPUs) | 1.66 (40 min) | 0.31 (first 79 min) |
  | the cgroup's memory peak, page cache included; soft-limit crossings | 1.7 GiB in 40 min; 45,823 in the first 22 min | 1.30 GiB in 79 min; none |

  Not a controlled same-input benchmark: consecutive live windows on the same server and warehouse, both early
  evening. The process's own resident set did not fall (551 MiB at 22 minutes before, 740 MiB at 79 minutes after,
  rising with uptime); what fell is the database's reading through the page cache. The buses published are the
  same; the freshness figures' window (the last hour) and the expired count's scope (positions received in the last
  24 hours) changed, and each says so. The release record (`docs/RELEASE.md`, 2 October) has every figure's metric,
  unit, window and sample.

  **The drawing's own delay, unchanged in code.** `PLAYBACK` (`lib/motion.ts`) draws a bus the median age of its
  reports on arrival plus 20 s behind real time, held between 30 and 60 s, so it has a report interval in hand.
  Measured once a second on a chosen bus while it was reporting (a stop's first coming bus, as a passenger chooses
  one): before, an 85 under way for 20 minutes, 1,185 samples; after, an 86 under way at Oxford Road, 745 samples.

  | the chosen bus | before | after |
  |---|---|---|
  | drawn behind real time (median / p95) | 61.9 / 70.8 s | **35.6 / 35.6 s** |
  | its newest report's age at that moment (median / p95) | 68.3 / 86.3 s | 28.6 / 42.8 s |
  | the margin the drawing kept behind its newest report (median / p95) | **−5.2** / 18.1 s | **7.0 / 18.7 s** |

  Before, the reports arrived older than the 60 s ceiling allows, so the drawing ran out of them and waited at
  the newest more than half the time, the fits and starts and repositionings of 30 September. After, the margin is
  what the design intends, and the card's "as it was about N s ago" reads the delay drawn. Nothing in the animation
  was shortened to hide a delay: it is later than the data by the margin it needs, and the data arrives younger.
  The first "after" run chose at Piccadilly Gardens, where every bus listed was arriving at its terminus and went
  quiet; it is kept (`outputs/probes/delivery/after.json`), summarised only while its buses reported, and the run
  above was made at a stop mid-route instead.
- **Left, measured, not changed in this pass:**
  - **The browser's poll.** The page asks every 20 s, unaligned to the collector, which now writes every 20 s:
    a page's wait is fixed by when it was opened, anywhere from 0 to 20 s (the "before" run, whose clocks drifted
    past each other, saw 10.2 s at the median, 18.4 s at p95). Asking just after the next expected write
    (`publishedAt` + 20 s + the ~1.3 s to write it) would take about 10 s off the median. Not done here: it changes
    how every phone polls, and needs its own check.
  - **The database load, 3.4 s, now the largest of ours,** and growing: its classification joins each payload's
    reports to all 12.8 million stored observations by identity (`CLASSIFY_SQL`, `pipeline/warehouse.py`).
    Bounding the join to the payload's own range of observation times would give the same classification, since
    the time is part of the identity.
  - Upstream, 10.5 s at the median and 17.5 s at p95 when the feed answers, is the operators' and the feed's.

## 49. A bus with no checked road drawn over the houses beside its road — fixed 1 October 2026

**From the owner's phone, on the served site (`a549583`).** A Diamond 74 at Charlestown, Salford, on the night map:
"Another that seems to be flying and not on the road lol", then "Check that all busses don't do this".

**It was the drawing, not the data.**
- The 74 (BNDB YY73OYB, no timetable held for Diamond, so no checked road) reported every 20–40 s.
- Its reports from the server's raw captures (20:50:23–20:54:32 UTC) lay 0.3–3.4 m from Langley Road, Auckland
  Drive and Langley Road South.
- The drawing joins a bus with no checked road to its reports with straight lines, which cut every bend: the
  line between 20:53:32 and 20:54:02, the minute of the screenshot, ran up to **37 m** off every street.
- In the ride that put the bus inside blocks, and the buildings faded round it, so it looked like flying.

**All buses, measured** (`scripts/evaluate-fleet-playback.mjs --osm [--streets]`): every bus in a recording is drawn
as the page draws it, and each drawn frame (every 500 ms) and each report is measured against the map's own
drivable streets and buildings (`scripts/osm-streets.mjs`, the OpenFreeMap tiles the page draws).

| buses with no checked road | 22 Sept evening (216 buses): straight lines | streets | 30 Sept night (186): straight lines | streets |
|---|---|---|---|---|
| drawn more than 10 m from any road | 10.0% of frames | **0.82%** | 9.1% | **1.4%** |
| more than 20 m | 1.27% | **0.11%** | 1.41% | **0.14%** |
| inside a building | 6.9% | **2.6%** | 4.4% | **1.1%** |
| buses ever more than 20 m off | 136 | **33** | 103 | **26** |
| their own reports more than 10 m off a road | 4.6% | | 3.8% | |

The streets column is the page as released: the same tiles, cut at their edges, in one set grown a tile at a time
(below). The first version read the streets round each box (0.84%, 0.11%, 2.6%; 1.5%, 0.17%, 1.2%).

Buses with a checked road were already on it (0.85% and 0.14% of frames more than 10 m off), and are unchanged.
What stays "inside a building" is buses on the road under a bus station's roof: Stockport Interchange and the
Trafford Centre, whose roofs are mapped as buildings over the bus lanes.

**Fixed: a street track** (`lib/streets.ts`). A bus with no checked road is drawn along the map's streets between its
reports, which the drawing takes as it takes a checked road (`lib/motion.ts`). It is never a checked road, and is
never said to be one:
- the front view, the road ahead and the arrival estimate read the checked road alone;
- the card's explanation says the streets are the nearest to both reports, the way a bus could have gone in the
  time, "not a road checked against this service's own reports";
- a report off it is never held as a fault, as one off a checked road is.

**The rules, each forced by a fault the fleet check found on the way:**
- *One-way streets.* Driven only their way, and each report snapped to the carriageway running the bus's way. Of a
  dual carriageway's two lines 10 m apart the nearer was often the other way's, and the way between them turned
  the bus round.
- *No turning back.* A way turning back by more than 150° within 30 m, even round two right angles, is refused.
- *Scatter.* A standing bus's scatter back along the track is the same place; a creep forward extends it. Collapsed
  to the track's end, a standing bus was dated by its first report there ("as it was about 93 s ago" of a 23 s old
  report).
- *Junctions.* Hooks and kinks at a junction's clutter are cut, and each bend is rounded to a 10 m radius, so the
  body lies along the way it goes.
- *Kept and extended per bus, never rebuilt under it.* Rebuilt from each publication, the track changed shape under
  the bus: 44 of 334 buses faced more than 30° off their movement for over 1.5 s, and repositionings doubled. It now
  only grows at its newest end, starts again only after 90 s past its end, and is not cut within a ride.
- *Evidence kept.* A report the streets do not join is passed over, and a later way must pass within 25 m of it: a 52's
  track took a 526 m way round a block, and the bus was moved 40 m across it.
- *A map with gaps.* The map's tiles cut every road at their edge, and their simplification can drop the point where
  a side road meets another: loose ends within 2 m are joined, and "not joined at all" fell from 7.0% to 0.7% of
  consecutive reports (`scripts/street-joins.mjs`; 95% of all consecutive pairs are joined).
- *Its own streets.* The page reads the map's own z14 tiles round what it joins (`lib/mvt.ts`, a small reader held
  to the standard decoder on a real tile). Read from what the map had drawn, the ride at zoom 20 on a phone had 30
  pieces of street round the screen and no track.
- *No graph built in a frame.* The first version built a street graph for each set of tiles a bus's surroundings
  covered, inside the fleet's tick, three buses a tick. Timed on the night's fleet exactly as the page fed it (the
  real tiles, 3,256 extensions): 248 graphs over 105 tiles, 32 ms at the median and up to 213 ms each, and ticks of up
  to **447 ms** as a phone panned into the street zoom. The fleet's own diagnostic, a median of 20 ticks, hid it. Now
  the page holds one set of streets and one graph, grown as each tile arrives (`prepareStreets`), and a tick only
  routes: 0.07 ms an extension at the median, 0.8 ms at the 99th percentile. A tile's streets cost 10–14 ms at the
  median and at most 47 ms here, once, in the tile's own arrival and never in a frame; a phone is slower. The graph
  is about 1.4 MB a tile, started again past 20 tiles once most are no longer asked for (a large screen at the
  street zoom asks for more than 20 at once). `data-fleet-ms-max` now carries the worst recent tick.
- *Cut at the tiles' edges.* Each tile carries a road a little past its edge, simplified its own way, so the two
  copies of a road crossing an edge overlapped without meeting, and whether they were joined depended on which tile
  was read first: every difference between one set per bus and one set for all was at a tile's edge or corner, and
  the two orders joined 2,228 and 2,244 of the night's reports. Cut at the edge, the copies end together (2,393 of
  2,398 ends within 1.5 m across 141 pairs of tiles), both orders give the same tracks to 0.08 m, and 2,263 of the
  night's reports are joined, with 296 not joined in the time, against 2,228 and 335 at first.
- *A path keyed by its road too.* Keyed by its reports alone, a road that came after them was not used until the
  next report: at Charlestown the page had built the track and drew the bus on it in 0 of 120 frames.

- *Every bus at a stop's own zoom.* Street tracks began at zoom 14, but the fleet settled a bus's road only from 15,
  and a bus with no road settled was given no street track: at a stop's own zoom (14.2–15, where a stop opens on a
  phone) the whole fleet with no checked road was still drawn on straight lines, and buses with a checked road were
  too. Both now start at 14 (`FLEET_ROAD_ZOOM`). Found by the fleet check below, which the fixture's fleet failed
  once it was given streets at that zoom: a road arriving under a bus already drawn is a correction, eased at the
  drawing's 100 ms a metre, so the move onto its street (22–24 m for two fixture buses on a bend) is quick and
  smooth, once, as the street tiles come in; the pace check now judges the fleet after it.

**Verified.**
- `tests/streets.test.mjs` (11), `tests/mvt.test.mjs` (3) and `tests/motion-words.test.mjs` (1 more).
- `tests/browser/fleet.spec.mjs`, new: the fixture's fleet (no pattern, reports along a real road) at a stop's own
  zoom, 14.4 on the phone profile and 15.6 on the desktop. Every bus drawn within 2.5 m of its road once settled,
  where on straight lines two were 28 m and 31 m off it (the same reports through `lib/motion.ts` in Node); nothing
  faster than 60 m/s while settling (no jump to a newest report). The pace check: 11 m/s at most after it.
- `tests/browser/streets.spec.mjs`: the owner's 74 from its real reports, on the real streets
  (`tests/browser/recorded/charlestown-74.json`). On its street track in 120 of 120 frames on both profiles, at most
  1.6–1.7 m from the streets, where the straight lines were up to 37 m off them.
- **What it costs, measured:**
  - buses facing more than 30° off their movement for over 1.5 s: 9 of 334 and 5 of 302 (1 and 1 on straight
    lines). All are at bus stations (Stockport, Shudehill, the Trafford Centre, where buses reverse out of stands)
    or turning loops, which a straight line crosses flat.
  - On the night recording, whose reports arrive 44 s old (backlog 48), 56 buses were drawn over 75 s behind at
    some moment, against 43. Most are marginal (75–78 s), the street a little longer than the line at the same
    pace.
  - A standing bus can be dated earlier for a few seconds when a publication's reports straddle the start of its
    street track (an X43: "133 s" for 4 s); it does not move.
- Repositionings fell: 42 to 35, and 305 to 259.

## 50. Hard to find the way, and hard to go back — fixed 1 October 2026

**From the owner, after a conference across the city:** he had parked a little way off, wanted the buses there, and
found the page hard to get round: "when you click on something … it's hard to go back if I clicked on something or
searched … need it to be simpler to use and navigate".

**Walked first, as a phone on the served site** (`scripts/probes/nav-study.mjs`: 390 × 844, touch, location allowed,
at a car park about 1.5 km from Manchester Central). Of its eight steps one passed (Back from a bus's details).
What it found:
- **The phone's Back was not the page's.** Only a stop was a step in the browser's history; the search's matches,
  the planner, a bus's details and the ride were the page's own state. From the search's matches Back left the site;
  from a chosen journey it went to an empty start, the destination, the options and the start all gone.
- **The main search found no places.** "Manchester Central" gave four stands of the coach station; a venue by name
  was found only inside **Plan**, a separate button.
- **The planner's places were drawn off the screen.** Its list sat under a wrapper with no position, so it was placed
  against the whole panel and drawn below the bottom of the screen, on a phone (y = 874 of 844) and a computer
  (795 of 768) alike: "9 places found: pick one to confirm it", and nothing to pick. Since the workspace of 22
  September. The planner's checks chose places by dispatching an event, which reaches a control nobody can see.
- **A destination and no start showed nothing at all.** Location was allowed, but **From** stayed "Choose a starting
  point", and nothing said that was what was missing.
- **The planner had three ways out** (Close, Back, Show map), **the stop none**; a chosen journey opened its stop
  scrolled to the departures, the plan (where to get off, the walk on) at the foot of the panel; and a journey with a
  change wrote no history at all, so Back behaved differently for the two kinds.

**Now:**
- *Every screen is a step* (`lib/nav.ts`, `docs/JOURNEY_STATE.md`): the search's matches, the planner, a stop, a bus's
  details and the ride. The page's own Back, on every screen but the start, is the phone's Back and says where it
  goes: "Back to your options", "Back to Stretford Mall (Stop A)", "Back to the start". With none of the page's own
  entries below (a shared link), it goes to the start, not off the site. Back from a bus keeps it chosen, as the
  page's own Back always has. A reload keeps the screen; Back never begins a ride. Escape is Back on a computer.
- *One search, places too* ("Stop, bus number or place"): routes and stops at once, places (postcodes.io and Photon,
  as the planner) as they come, after the first three stops; a place opens the planner there.
- *From here, where allowed*: the planner starts from My location when the page already has the location allowed,
  and otherwise asks **Where are you starting from?** with **Use my location**.
- *The planner's places are on the screen*, in the panel's own flow under their field.
- *A chosen plan leads its stop*, with **Other options** (back to the list, the places kept) and **New destination**.
- *Less of where the passenger is leaves the page*: the place providers' ranking point is rounded to about a kilometre
  (it was sent to the metre).

**Verified.** Node 349, Python 187; the full gate on the final build 483 passed, 51 skipped, none failed (1.4 h);
`tests/browser/finding-the-way.spec.mjs` 9 of 9 on the served site; and the same walk on the served site with real
data and the real place providers, **7 of 7 steps** (1 of 8 before). Deployed as `95d1df6`. Emulation only: the
phone's own Back gesture is on the physical-device checklist.

## 51. Planning a journey and then making it: easier, the way Google Maps does — built 4 October 2026

**From the owner:** "any way you can simplify it more and also when i plan a journey can it be easier similar to
google maps where their walking help to the bus stop then when your in the buss you can follow it".

**Walked first, as a phone on the served site with real data** (`scripts/probes/journey-study.mjs`, 390 × 844,
location allowed, "Didsbury" from Oxford Road; 4 October, about 17:58 BST):
- each option was 457–458 px tall and 128–129 words, four sentences of legs, walks and tracked buses before its button;
- choosing one opened the boarding stop's whole board: ten sections, the plan's one line at the top and the walking
  help (the stop's walk guide) 2,743 px down, under 1,183 px of services and 1,167 px of a suggested bus's card;
- from the plan there was no next step at all: no "I'm at the stop", no "I'm on the bus", nothing that said where to
  get off once riding. Following a bus meant finding it in the board, opening its details and pressing Ride along.

**Now** (`lib/trip.ts`, `components/trip-view.tsx`, `components/plan-panel.tsx`; `docs/JOURNEY_STATE.md`):
- *Each option in one look*: walk minutes › the bus › walk minutes; leave–arrive and how long; "Leave in 4 min · 142
  18:04 from Oxford Road Station (Stop B) · at Didsbury Village 18:35 · by the timetable, not live"; **Go**. The legs,
  the tracked buses and the change are folded under it. 215 px and 64–67 words, on the same journey.
- *Go starts a trip*, a screen of its own over the options (Back returns to them, with one line back to the trip):
  **Walk to the stop** (the walk estimated, or a walking route on request, with when to leave for which bus and how far
  you are) → **Wait** (the next buses by the timetable on one line; the leg's buses on their way, a bus on the chosen
  connection said to be) → **On the bus** (stops to go by its last report, the next stops by name, then "Get off at
  the next stop", felt as well where the phone can) → (**Walk to the second stop** → **Wait** → **On the bus**) →
  **Walk to the destination**, and arrival.
- *The device's own location moves the walks on*: at the stop the wait begins by itself, once; arrival at the
  destination is said. Getting on and off a bus is the passenger's word; when more than one bus could be theirs the
  page asks, and a bus beside a device that has left the stop is offered, never chosen.
- *Following*: the bus boarded is chosen and followed on the map, and **Ride along** carries the stop to get off at and
  "I've got off" on the ride's own card. On a phone a followed bus is now held in the middle of the map the sheet
  leaves; until today it was held at the middle of the canvas, which at half a phone's height is the sheet's top edge.
- *The map frames each step once*: the walk and the stop; the stop and the bus coming when within 400 m (or on
  request); the bus ridden; the walk between stops; the walk on. No bus is suggested during a trip: a suggestion drew a
  second label, a Ride along button and a line about it over the very stop the step framed.
- *Kept*: a reload, a look at the stop's board or a bus, and the ride each come back to the trip at its step, with the
  bus boarded. A link carries the journey and starts it from its first step. End, New journey or a new destination
  clear it. The journey card for a journey with a change is retired; its chosen connection, the change offered and
  never imposed, the onward times, withheld times, the extra time to change and Share are in the trip.

**After, on the same walk with real data** (this build, the served site's own data; 4 October, about 18:00 BST): every
step a screen of its own, none needing a scroll; "I'm at the stop" at 758–804 px and "I'm on the bus" at 784–830 px of
844, both on the screen as it stands; the walking route asked for from the walk's own card; "Which bus are you on?"
offering the 142 two stops past the stop and the 42B two before it; on the 142, "23 stops to go"; Ride along with
"Get off at Didsbury Village (Stop E)".

**Found on the way:**
- a followed bus held at a phone's sheet edge (above), fixed for the flat map and for a fit to one place;
- a trip restored after a reload did not take the device's location up again, so Back showed a planner with no start:
  now it does where location is already allowed, as the planner itself does;
- real services' longer names (the 142 with the 42 and 42B, three destinations) pushed the step's action under the
  half sheet where the fixtures' short ones did not: the card was reordered and the sibling lines said once ("for the
  142, 42 or 42B, any of them"); the study probe records whether the action is on the screen, and a check holds it
  against a leg of three long-named lines (opportunity 82);
- the ride's own Details, on a trip, left the trip's screen in front of the bus's details the history had opened;
  fixed, with a check.

**Not claimed, and left open:**
- Times are the timetable's. On a bus, a clock time is given only from that bus's own journey where its timetable has
  been checked against its buses (the rule of the bus card); otherwise the stops to go. No arrival is predicted
  (predictions stay off in both directions).
- Getting off is not detected: "I've got off" is the passenger's. A stop reached is judged by the device's location
  within its accuracy (35–60 m), never measured on a phone.
- Nothing alerts a phone whose screen is locked or whose browser is in the background: there are no notifications.
- Emulation only: the alert's vibration, the location at a stop, a locked screen on a bus and real walking are on the
  physical-device checklist.

**Verified:** Node 358, Python 191; `trip.spec` 10 passed (both sizes), and the connection, planner and finding-the-way
specs restated around the trip; the full gate on the final build 491 passed, 51 skipped, 2 failed, both the phone's
checks that measured a followed bus by the camera's centre (moved on purpose, above), restated and passing on the gated
build (`selection.spec` 23, 1 skipped). Deployed as `ace6538` on the owner's word.

**Found on the served site that evening, and followed up:** the 142's family had five lines by evening, one more than
the check's three, and the wait step's action fell off a phone's screen (815–861 px of 844). A long family is now
"142 +4" on its pill and "any 142, 42, 42A, 42B or 42C" beside Go; the wait step lists the nearest coming bus with its
distance first, and a second only without times; the check has five lines. Real walk after: 777–823 px.

## 52. The first look, the way to the engineering, and a shared link — fixed 5 October 2026

**From the owner:** an audit, nothing changed: the first impression, and for a hiring reviewer the way from the start to
the engineering; copy, controls, phones, states and accessibility; at most five changes. Then the approval of all five,
with four usability fixes found by the audit, a single attempt to reproduce a possibly hidden connection message, and
conditions: movement between reports, labelled estimates and the switched-off arrival predictions said apart; "any"
only where every service listed is valid; a shared link opening the right details, with true states and Back and
Forward. No pipeline, data contract, prediction gate, privacy or wider motion change.

**Measured first, on the served `ace6538`** (`outputs/audit/`, Chromium emulation at five sizes, the served data):
- *Following a live bus:* 2 taps from a clean start (Or try Ride-along, then an offer), no typing or permission.
- *To the engineering:* 2 activations, but only through a GitHub link below the four steps (862 px down on a 390 px
  phone, 960 px at 360).
- *axe-core 4.11.4:* the first screens clean; *Behind the data* three violations (five kinds once each tab was scanned).
- *Touch:* the Ride-along entry a 144 × 37 px line of text; the route picker's select 32 px tall.
- *At 360 px:* "Stop, bus number or plac"; "LIVE POSITIONS · 21S A…".
- *Fit journey* offered with nothing chosen, moving the camera about 35 m; its name promised "you, your stop and the
  selected bus".
- *A shared bus link* opened the start, its card under the fold saying "· not in the list below" with no list there; a
  bus tapped on the map opened its details with "Back to the 38".
- *Copy:* the Evidence view said the bus never moves between reports (untrue since 21 September); the recording said
  delay and reliability figures "will appear".

**Now:** the site says what it is under its name ("Live Manchester buses"); **How it's built** opens on the architecture
and the evidence; axe-core finds nothing on its three tabs; the copy says what is shown; a shared bus link opens its
bus's details over its stop or the start, with true states while loading and when the bus is gone; Fit journey is
offered only with something to frame and named by it; Try Ride-along is a button and the route picker one whole target;
nothing is cut short at 360 px. The commits are listed in `docs/RELEASE.md` (top).

**Verified:** Node 358, Python 191; axe-core 0 violations on each tab of *How it's built* at 360, 390 and 1280 px;
the full gate on `f9acb61`'s build 554 checks, 501 passed, 52 skipped by design, 1 failed: a check that read a moving
planner card in two calls, restated in `5fa0f2e` (`trip.spec` 30 of 30 on the gated build). Deployed as `b7af0f0`,
served byte-identical to the gated build but for its stamp; on the served site the shared links (a live bus, a gone
one), a map-tapped bus's Back, Fit journey and the 360 px first screen each as intended. Emulation only.

**Left:**
- The card's head repeats "Last reported near …" under a bus with no stop chosen, as the block below it says; so before
  this pass too.
- Accessibility is checked by hand, not in the gate (opportunity 83): adding axe-core as a development dependency is the
  owner's decision.
- The connection message on a real slow mobile network, with the service worker's saved copy, is not verified.
- From a shared bus link, the view from above (preview only) is one Back away, at the start.
- The search no longer says "number"; a bus number is still found by it.

## 53. The Operations record and its view called a live server an archive replay on a local machine — fixed 9 October 2026

**Found** reading the served site before a public post: the Operations view, the page a reviewer opens from *How it's
built*, labelled its record "HISTORICAL ARCHIVE REPLAY" and "LIVE RUNS ARE NOT IN THIS RECORD", captioned its newest
source "When the archive published the file upstream", and ended on two notes: "Every run listed here is a historical
archive replay. Nothing is collected live" and "This pipeline runs in one local WSL process … there is no scheduler and
no hosted worker yet". Under them, the server's own record: 45,220,781 reports read from 74,560 source files, and its
run history of live captures and nightly rebuilds. All of it was fixed text from the archive-only release of mid-
September, published by the hosted server for nineteen days.

**Now:** the view labels itself from the record's own runs (`runKinds` in `lib/operations.ts`): LIVE RUNS, HISTORICAL
ARCHIVE REPLAY or both, and its captions follow. The record's first note is written from its runs (`notes_for` in
`pipeline/operations.py`), and the note about a local process is gone: where the pipeline runs is the deployment's to
say. The recorded sample's own counts are named as the sample's ("Published in the recorded sample"). The served
record's notes change at the next nightly rebuild, which writes it; the view's labels change on deploy.

**Verified:** `tests/test_operations_notes.py` (4), `tests/operations.test.mjs` (`runKinds`), and an
`operations-jobs.spec` check serving a record of live runs (both profiles). Opportunity 80 has the pattern.

## 54. The server filled its disk, and nobody was told — fixed 28 December 2026

**Found** by the owner: the site was up and eight days out of date. From the server's logs and records:

| When | What |
|---|---|
| 24 October | the last timetable rebuild that succeeded; every night after it failed |
| by 30 November | on most days the collector ran out of memory some 20 to 30 times and restarted |
| 10–11 December | no disk left for temporary files; hundreds of restarts a day |
| 20 December, 03:36 UTC | the last publication before the owner noticed. 20 to 28 December was not collected and cannot be |

**Three causes, one of them ours to have seen.**
- Raw responses were to be kept 14 days, but the cleanup had been left off awaiting approval: 20.6 GB of a 38 GB disk.
  On 9 October the disk was read at 34% and its growth was not worked out.
- The warehouse kept every observation under one primary key: 103 million rows, 9.2 GB, most of it index, for a
  collector held to 1 GB.
- `v_publishable_observation` was a correlated `NOT EXISTS`. In the nightly rebuild's join it wrote about 7 GB of
  temporary files and failed; written as an `ANTI JOIN` it takes 2 s and writes none.

The watchdog reported it every five minutes, to a log.

**Now:** the 14-day cleanup runs, on positions only (as written it would also have deleted timetables still in use);
days older than 16 move to verified Parquet files (`pipeline/archive.py`) and still count in every total; a query may
spill at most 3 GB; the evaluation's copy of the warehouse is skipped where room is short and deleted after use; and
`watch.yml` checks the site from outside every half hour and opens an issue for the owner.

**Checked on the server's own data, copied here first:** 377,697 raw files each matching the SHA-256 in its name; the
9.2 GB warehouse became 1.16 GB and 83 Parquet files of 2.0 GB, together the same 102,921,048 rows and the same hash,
every total equal; under the server's limits the rebuild took 64 s and a night's archive 12 s, neither spilling.
`tests/test_archive.py` (4), `tests/test_disk_safeguards.py` (9).

**Found while checking the fix:** the collector downloaded its four timetables before its first position, and hourly
inside the position loop. With the timetable server slow that day, a restart published nothing for about three minutes.
The downloads now run beside the loop (`TimetableDownloads` in `pipeline/collect.py`), and every warehouse write stays on
the collector's own thread.

**Left:** the archive grows about 9 GB a year, and the alert at 75% is what will say so. Off-server copies are still made by
hand (`deploy/backup.sh`).

## Explicitly not doing
- Spark, Kafka, a warehouse cluster or an orchestration platform for a dataset this size.
- An AI feature added to claim AI engineering. A model earns its place or stays out.
- Background location tracking, or any promise of continuous coverage.
- A second hosted prototype. One repository, one site.
