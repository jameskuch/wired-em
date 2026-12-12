# Changelog

## Unreleased

### Two browser checks fixed (2026-12-12)

- `tools/check_app.py --only narrow` selected Location 1328721 of Inferior Monkey c1178, which is gone from Viking (it and 1328723, the two thin annotations the curve fit pulled toward the soma, answer 404 since 2.57.0's checks). It selects the soma's 1557441 now: 8 of 8.
- `tools/check_app.py --only flatten` clicked the first point whose ray met c943's surface, but the check draws the skeleton too, inside a surface 0.92 opaque, and a click within a few pixels of a skeleton line names the skeleton first (the right-click menu's order, `contextmenu.js` `listCandidates`). The readout then gave the skeleton's depth: -47.94 µm where the surface was at -47.84; on c943, 18 of 164 surface points pick the skeleton, 0.1 to 1.2 µm deeper. The app is unchanged; the check clicks a point where the click names the surface: 31 of 31.

### The public copy is Heimdall, and its CI passes again (2026-12-12)

- **The public copy is now Heimdall, at <https://github.com/jameskuch/heimdall>.** It was Wired, at github.com/jameskuch/wired-em, from 2026-10-20; GitHub redirects the old address, its issues and clones. README, CONTRIBUTING.md and CITATION.cff name it, and `tools/publish_public.py` pushes there from the clone `heimdall-public` beside the main checkout (`wired-em-public` is left as a link to it, for worktrees made before).
- **GitHub's CI on the public copy had failed on every release since 2.55.0, all four test jobs, and the app was not at fault.** `test_what_the_schema_greys_out_is_what_the_build_ignores` builds c943 under each of the render schema's 46 inert rules, and 21 of them are Screened Poisson's, which needs the optional pymeshlab; the CI installs `[web,dev]` only, so each job stopped at the first of them with `MeshlabUnavailable`. Without pymeshlab the test now leaves those 21 out and checks the other 25 (its floor is 20), as `test_poisson.py` and `test_meshlab.py` already skip. With pymeshlab hidden, the old test fails in 2.1 s and the new one passes in 6.5 s; with it installed, all 46 are built as before (87 s).
- **`test_a_job_is_given_its_result_before_it_is_called_done` failed now and then, on one job of a run (2.43.0, 2.53.0, 2.53.1 and two commits since), with "assert 7 < 5".** Its spy recorded the writes of every job, and the job the test before it leaves running (`release.wait(2)`) could finish on its own thread meanwhile, writing `result` True and `status` done ahead of the test's own. It now reads only its own two jobs' writes. With a stray job made to finish mid-test, the old reading fails and the new one holds; 0 failures in 15 runs beside the test before.
- **`test_the_stop_can_be_heard_after_the_pool_breaks` failed once, on GitHub's macOS runner (2.56.4): "ran out of memory" where a stopped build was expected.** Its pool breaks at once and a timer notes the stop 10 ms later, from another thread, while the build waits the grace for it; the test's fixture shortens the grace to 50 ms, and a timer thread started late on a busy runner missed it. The timer now starts when the pool breaks, so the stop comes after the break (the test checks that it does), and the build waits the production grace of 2 s for it; a passing build still waits only the 10 ms. With every timer made 60 ms late the old test fails as on GitHub and the new one passes (0.08 s); against a build that does not wait for the stop the new one fails; 0 failures in 10 runs of the file.
- The public copy's CI can be run again by hand: **Run workflow** on its Actions page (the `workflow_dispatch` trigger), with no commit to push.
- **`test_a_run_waits_while_every_core_is_held_and_says_so` failed once, on GitHub's macOS runner (2.60.0): the waiting run got 3 cores where the test expected 4.** The run holding the cores lets its four lock files go one at a time, and the waiter, looking every 20 ms, took the three already free, as `meshlab._cores` is meant to ("up to wanted, at least one"); the app is unchanged. The waiter's next look (its stop check before each wait) now comes only once the holder has let all four go, and the test waits for that look instead of sleeping 0.2 s. With each core let go 50 ms after the one before, the old test fails (it got 1) and the new one passes; 0 failures in 20 runs of the file.

### The package's license as an SPDX expression (2026-12-12)

- **Every build of the package warned that `project.license` as a TOML table (`{ file = "LICENSE.txt" }`) is deprecated, with "By 2027-Feb-18, you need to update your project", and the server upgrades setuptools on each full bootstrap**, so a full deploy after that date could fail at the package build. `pyproject.toml` now says `license = "MIT"` and `license-files = ["LICENSE.txt"]` and drops the "License :: OSI Approved :: MIT License" classifier, which setuptools refuses beside an expression. Both setuptools floors, the build system's and the one `deploy/bootstrap.sh` installs into the server's venv for `--quick`, are now 77, the first that reads the expression. Built with setuptools 84.2.1, the server's: the license warning 3 times from the old tree and none from the new. The two wheels hold the same files; their metadata says `License-Expression: MIT` instead of the license text inline and no longer has the classifier, and `LICENSE.txt` ships in both.

### The Viking browser check starts no program (2026-12-11)

- **`tools/check_app.py --only viking` started the real Viking and Viking Test on 2026-12-11 at 14:05, on a Mac where Parallels shares Windows apps: Parallels booted the Windows VM and Viking began a ClickOnce update.** The check's Chrome had "Always allow" for `viking` and `viking-test`, so every launch it let through went to macOS, and LaunchServices maps both schemes to Parallels' shared-app helpers. The launch page now reads its links with stand-in schemes that no program answers (`x-sbfsem-check-viking://`, `x-sbfsem-check-viking-test://`). Chrome still records each launch, still applies its rule, and a launch it lets through ends at "the scheme does not have a registered handler", with nothing handed on. Behind that, a guard in every document cancels a navigation to the real schemes before Chrome sees it, and the profile no longer has "Always allow" for them. If a program ever answers the stand-ins (asked of LaunchServices, read only), the launch tab's checks are skipped with that reason. `--launch-real-viking` hands the real links over as before. `--only viking`: 30 of 30, the 29 as before and one more that no real link reached Chrome. The system log has the 14:05:09 launch request for the Parallels app and none since the new runs.
- Measured on the way, in Chrome for Testing 148: Chrome lets through one launch per input. Time since the page loaded does not count. A first launch 8 s after its page loaded passes, and a new page's launch with no input since the last one is refused. `docs/viking-identity.md` now says so; the page's design (the other program on a button, not a timer) stands.

### The public copy's CI passes under pytest 9.2.0 (2026-11-20)

- **GitHub's CI on the public copy had failed since 2.43.0 (2026-10-28), the same two tests on all four jobs, and the app was not at fault.** That run was the first to install pytest 9.2.0; this Mac's venv still has 9.1.1, so the deploy gate stayed green. 9.2.0 undoes a `monkeypatch.setattr` by deleting an attribute that is not in the object's `__dict__`, and Starlette's `app.state` keeps its attributes in a dict of its own. Four tests in `test_web.py` that swapped in a temporary `cell_renders` so took it away from the module's shared app, and the next two that read a cell's detail (`test_each_tab_is_answered_from_its_own_copy_of_a_cell`, `test_a_load_with_manual_moves_names_its_copy_and_a_bad_move_is_a_400`) failed. Those four, and the library test that swaps `libraries`, now use a `swap_state` fixture (`tests/conftest.py`) that puts the old value back. `test_web.py` and `test_library_and_cache.py` under pytest 9.2.0: 2 failed before, 139 of 139 after; under 9.1.1, 139 of 139.
- The workflow uses `actions/checkout@v7` and `actions/setup-python@v7`, which run on Node 24; v4 and v5 drew a Node 20 deprecation warning on every job.

### Running, testing, deploying and publishing from a git worktree (2026-11-20)

- **A worktree's `.venv` is a link to the main checkout's, whose editable install imports the main checkout's `src`.** Shipping 2.47.0's toolbar check from a worktree ran into this four ways; each is fixed, with a test that fails on the old file (4 of 4).
  - The dev servers in `.claude/launch.json` served main's code and static files, not the worktree's. They now run with `PYTHONPATH=src` (`test_the_dev_servers_serve_their_own_tree`, skipped in the public copy, which leaves `.claude/` out).
  - `deploy/redeploy.sh` tested main's `src` and then shipped the worktree's. Its checks now put the tree's own `src` first (`test_redeploy_tests_this_trees_own_src`).
  - `deploy/sync.sh` excluded `.venv/`, a pattern that matches directories only, so a worktree's `.venv` link would have been copied to `/srv/sbfsem/app`. It now excludes `.venv`; the macOS rsync copies the link with the old pattern and leaves it out with the new one (`test_the_sync_leaves_out_a_venv_that_is_a_link` runs the script's own excludes through rsync).
  - `tools/publish_public.py` looked for the public clone beside the worktree (`.claude/worktrees/wired-em-public`), and with `--push` cloned a second, unconfigured copy there. It now finds the clone beside the main checkout from either, through git's common directory (`test_the_clone_is_found_beside_the_main_checkout_from_a_worktree_too`).

### The Render compare toolbar check follows the controls (2026-11-17)

- **One of `tools/check_app.py comparetoolbar`'s checks had failed since 2.24.0, the same on 2.46.0 and 2.47.0, and the app was not at fault.** Under Render compare's grid, the summary and the status line sit beside the controls where 760 px are left for them, and take a row of their own under the controls where not (the user's choice in 2.6.1). With c943 and the cell list at its usual width, that switch was at a 1,639 px window when the controls were Cell, Panes, Compare, Sync cameras and Error (537 px). Report… (2.21.0, 72.5 px) and Registrations… (2.24.0, 113.8 px) and their two 12 px gaps made the controls 210 px wider (747 px), so the switch is now at 1,849 px: 306 px of cell list and its handle, the toolbar's 12 px padding on each side, 747 px of controls, a 12 px gap and the 760 px make 1,848.9. Hiding the two buttons puts it back at 1,639 px. The check still wanted the switch between 1,500 and 1,800 px. The 760 px are still what the text needs: during a run of three panes the summary is 519 px at 12 min 05 s and the status line 219 px, 750 px with the gap between them, and both read in full at 1,849 px. So the layout was kept and the check changed. It now expects the switch within a pixel of where the controls end plus 760 px and the toolbar's padding, and checks that every width it measures has the layout that rule gives. The old window would have let a mutant with 600 px of room through (its switch is at 1,689 px); the new check fails it. `--only comparetoolbar`: 10 of 10 on a dev server serving this tree. The grid is one height idle and running at 700, 1,140, 1,440, 1,848, 1,849 and 1,920 px in both themes. The user guide and the stylesheet's comment now say "about 1,850 px".

### The right-click browser check passes again beside the view cube (2026-10-21)

- **Nine of `tools/check_contextmenu.py`'s checks, in `thin`, `layers` and `gesture`, had failed since 2.19.0 put the view cube in the 3D view's corner**; none was a fault of the app. The check takes "where the cell is drawn" from a screenshot of the canvas's box with the overlays hidden, and the cube, 144 × 172 px over the top-right corner, was not among them: on c1178 it was 7,534 of the 10,930 pixels taken for the cell, and all 36 of the 60 clicks that "found nothing" were on it (a click there reaches the cube, not the render). `gesture` pressed on the thickest drawn part, which was the cube too, so the menu, the pan and the wobble checks all pressed on it. Measured: 2.18.0's front end passes `thin`, 2.19.0's fails it with 36 of 60, and with only the cube hidden three samples of 60 pixels each miss none. The check now hides the cube with the other overlays, and stops with the names of whatever is still shown over the canvas rather than counting misses (it named the cube's 80 elements before the change). `--only thin,layers,gesture`: 21 of 21.
- **`candidates` had stopped at its first click, on the cube, and so never reached its last checks; one of them was too narrow.** After a row is clicked, the wider menu has to stay where it was, as `placeInside` puts it: at the click, or against the window's margin when its new size needs that. The check took the right edge as fixed, true only when the first menu already rested on the margin; at c1178's rim the first, 393.5 px wide, fit with 1.55 px to spare, and the 480.9 px one rests on the margin. It now allows either edge to rest on the margin, as it already did for the bottom. On 2.28.0 (`aa27301`): the whole check 127 of 128, the one left being this, then `--only candidates` 29 of 29.

### The Position shift browser check passes again under Field + fit (2026-10-20)

- **Ten of `tools/check_shifts.py`'s checks had failed since 2.17.0 made Field + fit the default correction for the Neitz volumes**, the same ten on 2.17.1's own front end, so none was a fault of the app. `moves`, `moveset` and `moveplane` expected c1178's plain copy to be `curvefit.1`; they now read the cell's own copy tag (`all.1` today) and look up the moves and the moved copy (`all.1.m…`) under it. The `moves` check that the moved copy's annotations and outlines are asked for while its surface builds now accepts them in the same tick as the last poll, as `regswitch` does: a surface the server already holds is answered by the first poll, and the two can share a 0.1 ms timestamp.
- **Two checks were measuring something other than what they meant to (measured before changing them).** `slicecolors` bounded the plane by its section's annotations alone, but the plane also frames the arrows drawn on that section, tails included (`planeRect`). Under Field + fit a closed curve on c1178's section 1159 moves 10.9 µm, and its arrow's tail widens what the section holds from 21.3 to 38.8 µm; the plane is exactly that plus its 5 % margin (42.6 × 23.2 µm). The bound is now taken against the annotations and their arrows, with the same tolerance, and the plane must still be a small part of the cell's 206 × 210 µm. `focus` counted yellow pixels in the frame drawn just after the camera closed in, before the page's frame loop redraws the selection's tube for the new zoom. In that frame the tube was the cell view's 2 px seen from 25 µm, several times as wide, and the arrow lay inside it (29,791 lit with the focused arrow, 29,955 without). The check now lets the page draw first: 1,856 with, 1,068 without. Full run on a dev server of this tree: 84 passed, 10 failed → 96 passed, 0 failed, 1 skipped (`layout`, which takes screenshots only with `--shots`; `moveplane` used to stop two checks early).

### A public copy on GitHub, as Wired (2026-10-20)

- **The project has a public home, <https://github.com/jameskuch/wired-em>, under the name Wired** ("visual tools for connectomics"). Each release is published there from the private repository by `tools/publish_public.py`. It leaves out the development notes, the AI-session files, colleagues' account names on the site and a paper we may not redistribute (`.public-exclude`), and replaces the server's address (`.public-scrub`). It refuses to publish when anything private or shaped like a credential is left, when a file is over 50 MB, or when a link points at a file it left out. Only committed work is published. The site, the library (`sbfsem`), its commands and the domain keep their names for now.
- README (Wired, how to deploy without naming the server, contributing), LICENSE.txt (the port's notice beside the original), CONTRIBUTING.md and CITATION.cff (GitHub's *Cite this repository*). CI (`.github/workflows/ci.yml`) now runs on the public copy: Ubuntu with Python 3.11 to 3.13 and macOS with 3.13; Windows joins once the suite has been run there. Tests: `tests/unit/test_publish_public.py` (new, 6: what is left out and replaced, every refusal, and a publish from a real repository and clone that carries only the committed tree).
- **The first public CI run found that skimage on Apple Silicon draws knife-edge pixels differently.** Its arm64 build fuses `x0*y1 - x1*y0` into one multiply-add (rounding `x1*y0` alone), so on GitHub's macOS runner two of the random-polygon cases came out 11 and 1 pixels away from the fill; `math.fma` reproduces exactly those pixels, and the x86_64 builds (this Mac's Python, the Ubuntu runners, production) match the fill bit for bit. The fill is numpy, which never fuses, so it gives one answer everywhere; where skimage fuses, `tests/unit/test_rasterize.py` now holds it to skimage's rule with each product rounded on its own (`unfused_mask`), and checks that rule against skimage itself wherever skimage does not fuse (+12 tests, all 3,600 random polygons). Rings the library hands to skimage itself (small, not finite, or too large) are still compared with skimage on every platform.

## 2.77.0 — 2026-12-12

### A workspace opens as it was saved, and a reload keeps the technique chosen

- **A technique chosen on a cell with traced outlines now survives a reload, a Restore and an opened workspace.** Before this, every restore seeded Voxel remesh, Original and Tube again on such a cell, so RPC2 c774 (769 discs, 363 outlines) set to Voxel remesh came back as Hybrid after each reload. Hybrid and Closed curve were always kept. The seeding was meant for sessions saved before the app seeded by annotations. Each saved cell now says whether it had traced outlines (`traced`), and a disc technique saved on a cell that had them is kept (`appcore.js` `seedsSavedRender`). Two cases are still seeded, with a note as before: a session or workspace saved before 2.77.0, once, since it carries no mark, and a cell traced in Viking since it was saved.
- **A saved workspace keeps Display's Flatten IPL and Mark damaged sections, and Open puts them back** (workspace version 2, its `page` field). In the browser's own session both still start off at every load. That rule came about because a box ticked once came back on every later load; a workspace is a view someone chose to save. Open sets both before the cells load, so each cell is built flattened or not once. The workspace also records how IPL depth was measured, but does not change Settings → *IPL depth measured*, which belongs to this browser; when a flattened workspace was measured the other way, the status line names both. Expert render mode, the technique and startup defaults, remembered renders and Looks belong to the browser too, and a workspace does not carry them. Opening a version 1 document leaves both boxes as the page has them. A page from before 2.77.0 refuses a version 2 document and asks to be reloaded (2.60.0).
- **Open keeps the surfaces the page already holds.** It emptied the page's mesh cache, so reopening a workspace of the cells on screen downloaded every surface again. The cache key names each surface's cell, copy, annotations, render options, flattening and IPL method, so a kept surface cannot answer another setting. In the browser check, opening a workspace of the two cells on screen asked for no surfaces; 2.76.0 asked for 4.
- Tests: `seedsSavedRender`, `workspacePage` and version 2 (`test_appcore.mjs`), the `traced` mark (`test_session.mjs`). `tools/check_app.py --only workspace` (new, with `--traced 774 --traced-source RPC2`) chooses Voxel remesh on RPC2 c774, flattens and marks damaged sections with Inferior c943 beside it, saves, turns both boxes off and opens the document: 11 of 11, and 7 of 11 fail on 2.76.0's page. damaged, flatten and auditbugs: 47 of 47.

## 2.76.0 — 2026-12-12

### Render compare's error map by section

- **By section, a button on the error map's Hide within row, opens a strip of the render's error section by section, from the first annotated section to the last.** Each section has a red bar up for how far the render is too big there and a blue bar down for how far it is too small. Each bar is the mean distance past the tolerance and is half opaque at no height, solid at full. Every pane's strip has the same scale, the tallest bar in any of them, which its readout gives ("full height 4.09 µm"). A gray block is a run of sections with no annotation. Point at a section and the readout gives both means, the share past the tolerance on each side and the farthest point ("section 914: ▲ 0.82 µm (92 %) · ▼ 0.016 µm (42 %) · worst +2.13 µm" for c1178's Closed curve). Click it and every pane flies to that farthest point and turns about it, as a worst spot does (2.73.0); the strip marks the section. The strip belongs to its pane, and whether it is open is kept with Render compare's settings.
- **A section's error is read as the worst spots read it.** Too big comes from the surface: each vertex counts on the section of its nearest annotation, by its area, and surface buried inside the render does not count. Too small comes from the annotations' rims: each rim point counts on its own annotation's section, by the stretch of wall it stands for, so a process the render leaves out still shows. The surface that bridges a hole in the annotations counts on the sections at its ends, so the hole shows as a spike on each side. Measured on Inferior Monkey c1178 (627 annotated sections from 622 to 1270; gaps at 682, 820 and 916 to 935), as the app builds it:
  - Closed curve's two worst sections are 914 (0.82 µm too big) and 936 (0.53 µm), the edges of the 916–935 hole, against a median of 0.017 µm.
  - Original's hole edges are 0.80 and 0.60 µm. Its worst sections are 1123 to 1157 (up to 4.09 µm too big), and the too-small lane shows a run from about 1150 to 1250.
  - On c943 with the library's defaults, Closed curve's worst sections are its missed ends, 1590 to 1598 (0.32 to 0.46 µm too small).
- The server sends `signed_sections` with each deviation result (`meshdiff.section_profile`): per annotated section, the surface area and rim wall, the two means and shares past the tolerance, and the farthest point and where it is. On c1178 it takes 29 ms of a 5.7 s map. A server before it sends none, and the page then shows no button.
- **The Hide within row keeps its slider and value on one line in a narrow pane**, with the two buttons under them. Its value box was the page's input box, white in the light theme on the always-dark legend; it is drawn on the legend now.
- Tests: `section_profile` by side, by section and with buried surface, and the map only when told the sections (Python); the strip's lanes, scale and pixels (`test_errorpaint.mjs`); the strip in Render compare, its readout, shared scale, flight and settings (`test_compare.mjs`); the setting (`test_comparesettings.mjs`). `tools/check_app.py --only sectionstrip` opens, reads and clicks the strip with a real mouse, 7 of 7 (`--shots` writes the legend at 1440 and 1024 px in both themes); worstspots 7 of 7 and errorthreshold 5 of 5 as before.

## 2.75.1 — 2026-12-12

### Bridge skips' Screened Poisson help says what it does not govern

- **Bridge skips' Screened Poisson help now says that the surface's slopes are not this setting's.** Each outline's slope is read from the same surface up to 1 µm above or below whatever Bridge skips is set to (`poisson.REACH_UM`, fixed), across sections other branches fill, so only the lids follow it. Measured on this Mac in 25 builds at the app's defaults (2026-12-12), Bridge skips 3 µm with the reach at 1 builds the same surface, to the byte, as the default on RPC2 c774, RPC1 c262 and c2628 and Inferior c1178: none of nine traced or mixed cells has a section the whole cell skips for more than 0.35 µm. Tying the reach to Bridge skips gained nothing at 3 µm (the mean distance from the annotations within 0.0001 µm, the surface moving at most 0.23 µm on 0.3 % of it or less) and at 0 split c1178 into 2 pieces and moved 6.6 % of c2628's surface more than 0.05 µm, so the reach stays fixed. With Follow links 0, c1178's 1.89 µm gap at sections 916 to 935 is bridged at 3 µm and loses its lids: the surface moves up to 0.47 µm and stays in 7 pieces, at a reach of 1 or 3. The user guide's Screened Poisson section says the same.

## 2.75.0 — 2026-12-12

### A surface's vertices are kept once in the browser, and the page counts what the GPU holds

- **The page keeps a finished render's vertices once, as float32, and draws from that array** (asked for 2026-12-12, after RC1 c9025 at 0.0125 µm was measured in a tab). It kept them twice: as float64 in its mesh cache (for Undo) and as float32 in the drawn surface. A vertex is now read from the binary reply straight into float32, the number the JSON carries narrowed once, as the GPU buffer always narrowed it, and the drawn surface takes that array as its positions (`api.js` `decodeMeshReply`, `render3d.js` `meshPositions`; the faces were shared already). Nothing in the page reads the vertices but the renderer: picking reads the surface's float32 positions, and the Section view and the level sets are not given a cell's surface. On c9025 (18,897,270 triangles) the page's typed arrays went from 670 to 454 MiB and the tab's memory after drawing from +750–819 MB to +617–704 MB. The mesh cache's 24 million numbers are now about 100 MB, where they were up to 200.
- **The cost chip counts the browser's memory, the tab's and its GPU's: 90 bytes a triangle, where it counted 60, the tab's alone** (`estimate.TAB_BYTES_PER_TRIANGLE`). Measured on c9025 in Chrome for Testing on an Apple M4 Max (WebGL through Metal, so the GPU's copy is the machine's memory), each process's `footprint` from the page with no cell to the cell drawn and after a forced garbage collection: the GPU process grew by 871 to 1,062 MB, and the whole browser by 1,586 to 1,678 MB with this release's page (84 to 89 bytes a triangle) and 1,643 to 1,891 MB with 2.74.0's (87 to 100). The estimate said 1,134 MB; it says 1,701 MB now. The limit stays 2.4 GB a cell, which is now about 27 million triangles, where it was 40 million counted short: a Closed curve build of traced outlines past about 17 million voxel faces is built at the finest size that fits the browser (refused, in Settings' expert render mode). c9025 at 0.0125 µm fits: 19.4 million triangles estimated before it was built, about 1.75 GB, and about 2.3 GB with Outline blur none. The chip's words say "in the browser (the tab and its GPU)" where they said "in this tab", and the reason under a red chip is "browser memory".
- Tests: `test_estimate.py` +1 (the page priced at least at what c9025 measured, at most 10 % over), `tests/js/test_meshbinary.mjs` 14 (+1: each vertex the JSON's number narrowed once; the decoded vertices a Float32Array), `tests/js/test_renderestimate.mjs` (the new words). Browser checks: `check_renderer.py --only layers` 33 of 33 (+1: a Float32Array mesh is drawn from its own array, an Array mesh from a copy, the same index, normals, colors, ray and pick), `check_app.py --only draws,undo` 10 of 10 on c943 (Undo draws from the shared arrays again without asking the server). The c9025 numbers came from production's page through an SSH tunnel to its loopback, with this release's `api.js` and `render3d.js` put in its place for the second run.

## 2.74.0 — 2026-12-12

### Closed curve can draw its outlines without MATLAB's blur

- **Outline blur, a new Closed curve option at Expert under Outline detail** (asked for 2026-12-12: the most accurate surface, "without averaging or rounding"). Closed curve rasterizes the outlines and discs and, as MATLAB's `smooth3` did, averages the raster with a 3×3×3 box before it draws the surface at one half. The box draws each outline as the mean of three sections, averages away an outline that overlaps neither neighbor's, and breaks a process under about a pixel and a half in radius into beads. Outline blur chooses: **across 3 sections** (the box, the default everywhere, so every surface is as it was), **within each section** (a 3×3 box in the section's plane: the pixel steps averaged, no section mixed with another) or **none (as traced)** (each outline through its own section to within half a pixel, a step at every section). No annotation moves under any of them. Hybrid keeps the box.
- Measured at Outline detail 0.05 µm with Join gaps 5 µm, as the mean distance from the traced outlines to the surface and the outlines with a point more than 0.25 µm off, across 3 sections → within each section → none:
  - RC1 c9025 (2,634 outlines): 0.051 µm and 378 → 0.028 and 67 → 0.018 and 0; at 0.035 µm 0.041 and 284 → 0.018 and 5 → **0.012 and 0**, closer than Most accurate's Screened Poisson (0.018 µm), steps and all.
  - RC1 c410: 0.034 and 51 → 0.019 and 1 → 0.017 and 1. RPC1 c262 (1,279 outlines, 1,927 discs): 0.034 and 30 → 0.020 and 1 → 0.017 and 0.
  - RPC1 c2628 (4,003 outlines): 0.055 and 654 → 0.032 and 149 → 0.018 and 1, and 5 bodies → 7 → 2: the box breaks thin processes, within each section breaks more, none keeps them.
  - Inferior c1178 (178 outlines, 2,254 discs): 0.051 and 37 → 0.028 and 0 → 0.026 and 0; c16137 (194, 1,833 discs): 0.057 and 10 → 0.018 and 1 → 0.017 and 1. Discs gain as outlines do: each circle stands through its own section.
  - The price: 10 to 29 % more triangles within each section and 11 to 31 % with none; 3 to 5 times the box's creases within each section and 9 to 19 times with none (a step at every section); the build takes about as long (c9025 6.9 → 7.5 s).
- **The cost chip prices it.** Without the box a voxel face makes more triangles (`estimate.BLUR_TRIANGLES`: within each section ×1.29, none ×1.32, the most measured), so the triangles, the memory and the most voxel faces a build may have are counted with the factor, and a build gate priced by it; a surface built so leaves no record of the box's triangles a face. RC1 c9025 at 0.05 µm with none: the chip said 2.6 M triangles and 28 s, the build made 2,575,452 triangles.
- **The cache key names it only away from the box**, under Closed curve alone (`UNKEYED_AT_OFF`, `READ_ONLY_BY`), so every surface built before is found again and `GEOMETRY_VERSION` stays 8. The library and the API take `curve_blur` (`box`, `plane`, `none`; `volume.curve_volume_to_mesh(volume, blur=...)`, `curve_ties.tie_bodies(..., blur=...)`); each blur's block-by-block contour is the whole run's marching cubes, bit for bit.
- Its hover movie is three renders of Inferior c1178's wall at 0.05 µm, one per blur (`static/help/curve_blur.webp`). The summary under a cell's name says "Outline blur none" or "plane" only away from the box.
- Tests: `test_closed_curve.py` +9 (each blur block by block against the whole run; an outline its neighbors miss voted away by the box alone; each outline standing through its own section without the blur; a bad name refused; the option reaching a build and its key), `test_estimate.py` +2 (the triangles and the gate priced under Closed curve alone), `test_render_schema.py`, `test_geometry_version.py` (unkeyed at the box), `tests/js/test_renderoptions.mjs` (the keys, the counts, the summary, the signature hash re-pinned) and `test_exports.mjs` (39 geometry options in an export link). `tools/check_app.py --only blur` (new): 5 of 5, the control at Expert alone and under Closed curve alone, and a build with none against the box.

## 2.73.0 — 2026-12-12

### Render compare's error map lists its worst spots, and a click flies there

- **Worst spots, a button at the end of the error map's Hide within row** (asked for 2026-12-12). It opens a list of the places where the render is most wrong past the tolerance: up to ten, largest first, no two within 2 µm. Each row has its side (red dot too big, blue too small), the error it carries in µm³, how far off it is at worst and the section of the annotation that accounts for most of it; the row's hover names that annotation with its volume. Click a row and the camera flies there and turns about it. The pivot's ring marks the place, and with Sync cameras every pane goes too, so the same place shows in each rendering. Hide within leaves out the spots whose worst is nearer than it. The list belongs to its pane, shows four rows before it scrolls, keeps each row to one line (cut short with … in a narrow pane) and stays open or closed across visits with the other settings. The label "Hide within ±" no longer wraps in a narrow pane.
- **The server finds them by side** (`meshdiff.signed_spots`, in the deviation job's new `signed_spots`): too big from the surface (a vertex's area times its distance past the tolerance), too small from the annotations' rims (each rim point's stretch of rim, `rim_arcs`, times the slab, twice the tolerance, times its distance past it). Each side is seen from where it is, so nothing is counted twice and a process the render leaves out, with no surface there at all, is listed too. Measured on Inferior c943 with the library's defaults: the surface alone is too small past the tolerance on 0 to 2.2 % of its area, while 630 to 840 of 2,240 rim points lie outside Original's, Tube's and Closed curve's surfaces past it. A list from the surface alone would be all red. Closed curve's two dendrite ends left out (sections 1591 and 1596, 1.5 and 1.7 µm short) rank 2nd and 3rd. The search adds 0.02 to 0.03 s to a 5.4 to 5.7 s measurement on c1178 (Original, Closed curve). The older `spots` (unsigned, for the error drawer and the report) are unchanged.
- Tests: `tests/unit/test_meshdiff.py` (+2: the rim arcs, the spots by side), `tests/unit/test_measure_jobs.py` (the job's `signed_spots`), `tests/js/test_compare.mjs` 192 (+2: the list per pane, Hide within, the flight and the pivot in every pane, kept; none past the tolerance, an older server), `tests/js/test_errorpaint.mjs` 31 (+1, `worstSpots`), `tests/js/test_comparesettings.mjs` (the list kept). `tools/check_app.py --only worstspots` (new, with a real mouse): 7 of 7; `errorthreshold`, `comparememory`, `compareoptions`, `compare`, `comparetoolbar`, `compareconflicts` pass.

## 2.72.0 — 2026-12-12

### Render compare's error map: the tolerance counts as agreeing, and Hide within keeps only the worst

- **Error within the tolerance is drawn as agreeing** (asked for 2026-12-12). The tolerance is ± half the gap between annotated sections, the error a perfect render still shows between sections, and the band the legend's *within* share already counts (the server's `tolerance_um`: 0.045 µm on Inferior's 90 nm sections, 0.035 µm on a 70 nm volume). It is now the faint gray (0.125 opaque) whatever its side, and the color starts at its edge: full red or blue at the scale, solid half way there. Every color on the surface is then error a perfect render would not have. On Inferior c943, the vertices that were tinted inside the tolerance and are now gray: 34.9 % of Original's, 20.8 % of Tube's, 17.0 % of Voxel remesh's (by vertex, not area). The legend's bar draws the same band, and its stops are the paint at their places. With no tolerance from the server it is 2.70.0's paint exactly (`errorpaint.js` `signedErrorPaint`, `signedErrorAlpha`, `signedFaintGradient`).
- **Hide within ±, a slider under the color bar, keeps only the worst of the map** (asked for 2026-12-12). Surface and rim points nearer the annotations than its value, on either side, become a ghost at 0.04 opacity. What is left in color is at least that far off, still in its place on the cell, and the bar shows the hidden band as a dark gap with sharp edges. On c943 at 0.13 µm, 13.9 % of Original's vertices are left, 25.7 % of Tube's and 52.7 % of Voxel remesh's; at 0.35 µm, 1.4 %, 2.4 % and 11.7 % (Original keeps the soma's top and the end of its stub, both too big). At the left it reads *off*. It is one setting, in microns, for every error layer: a pinned scale moves the slider, not what it hides. It changes the picture only, never the numbers, and it is kept with Render compare's other settings, to the nanometer. Dragging it rewrites the colors where they are on the GPU (`Renderer3D.recolorMesh`, `recolorPoints`), so no mesh is drawn again and the camera stays put; a surface drawn otherwise is painted again.
- Tests: `tests/js/test_errorpaint.mjs` 30 (+3: the band, the threshold, the bar against the paint), `tests/js/test_compare.mjs` 190 (+1: the slider in every legend, the colors rewritten in place, the scale pinned, kept and put back, the fallback; the map test now with the tolerance), `tests/js/test_comparesettings.mjs` 10 (the threshold kept, and a bad one read as none). `tools/check_app.py --only errorthreshold` (new, with a real mouse): 5 of 5, the GPU's own color buffer read; `comparememory`, `compareoptions`, `compare`, `comparetoolbar` and `check_renderer.py` (229) pass.

## 2.71.1 — 2026-12-12

### Outline detail's 0.0125 µm, measured

- **RC1 c9025 at 0.0125 µm under Closed curve, Join gaps off, built on production** (2026-12-12 13:17 UTC, nothing else building, the defaults sweep waiting for it): 13,405,988 voxel faces, 18,897,270 triangles and 9,447,723 vertices in 96 s; the service's memory peaked at 4,277 MB (its cgroup's `memory.peak`) and the machine never had less than 10,396 MB free; the finished mesh was 340 MB as the page collects it. The estimate said 6,688 MB, 145 s and 349 MB before the build, and 6,524 MB and 141 s after it (1.41 triangles a face, the cell's own): it prices a build this size about 2.2 GB high, so Apply asks first where it need not quite, and the gate, which prices it at 11,801 MB from its 233 million voxels, runs it alone. Outline detail's help and the user guide give these numbers in place of the estimate's. What it adds to a tab is not measured; the estimate says 1.1 GB.

## 2.71.0 — 2026-12-12

### Outline detail 0.0125 µm at Expert, and heavy builds ask first

- **Expert's Outline detail list names 0.0125 µm (expert)**, below 0.025, at the request of a user who found RC1 c9025 most faithful under Closed curve volume at the finest size the list had (0.0215 µm, 7.3 million triangles). The other levels list what they did; a typed size is still any size at any level. The arrow keys step to it only at Expert.
- **Closed curve may have up to 20 million voxel faces where the server's memory for builds holds them** (`closed_curve.MAX_SURFACE_BUDGETED`; 10 million before). The build and its estimate are held to one limit, `estimate.surface_limit`: as many faces as a build of them peaks within `SBFSEM_MESH_MEMORY_MB`, never fewer than 10 million. Production's 9,000 MB holds 18.4 million for a cell traced with outlines and 15.1 million for one of discs; Join gaps keeps 10 million (joining costs 260 bytes a triangle more). Hybrid, Screened Poisson's lids and the library keep 10 million. c9025 at 0.0125 µm is 13.4 million faces, refused before; built on production after the release (2.71.1), 18.9 million triangles in 96 s, the service at 4.3 GB at its peak and the machine never under 10.4 GB free, a 340 MB download, with Join gaps off (at the app's 5 µm, joining keeps the 10 million faces, and the row under the controls offers *Join gaps off*).
- **Apply asks first** for any outline build estimated at more than half the memory the server gives builds and past no limit. The question names each cell's triangles, memory and time, and what the server is building now (`/api/health`): how many renders, their memory, how many wait, and what the machine has free. It is asked in the window the button is in (the render options may be in their own window). No means nothing changes.
- **A heavy build also waits for the machine.** The build gate counts only this service's builds; another program on the box (the defaults sweep, up to 7 GB of its own) can leave less free than the gate believes. A build priced at 2,000 MB or more now waits until the machine's `MemAvailable` holds its price (at most the budget) and 500 MB more; its card says "waiting for the server machine to have memory free". `/api/health` adds `machine_blocked` and `machine_free_mb`.
- **The page's limit is the tab's memory, not 500 MB of JSON text.** The page has collected meshes as binary since 2.15.0, so V8's longest string no longer bounds it; a cell may add 2.4 GB to its tab (about 40 million triangles). The estimate answers `download_mb` (18 bytes a triangle) in place of `json_mb`, and the chip's hover says what the page downloads.
- The gate's price caps (`CURVE_MAX_BUILD_MB`, `CURVE_TIE_MAX_MB`, `JOIN_MAX_MB`) follow the 20 million; a build priced past the budget runs alone, as before. No surface below the old limit changes, so `GEOMETRY_VERSION` stays 8.
- Tests: `tests/unit/test_estimate.py` (4 new: the face limit against the budget, Closed curve past 10 million where Hybrid is not, the build held to the limit its estimate names, the budget read from `SBFSEM_MESH_MEMORY_MB`; the page limit's test now the tab's), `tests/unit/test_library_and_cache.py` (3 new: a heavy build waits for the machine, a build priced past the budget waits for the budget free and nothing waits where the machine cannot say, `box_available_mb`), `tests/js/test_renderestimate.mjs` (the Apply question), `tests/js/test_renderoptions.mjs` (the Expert entry and the arrow keys), `tests/js/test_polljob.mjs` (the waiting text). Each fails on 2.70.0.

## 2.70.0 — 2026-12-12

### Render compare: a layer's options in a window of their own, and the error map faint where it agrees

- **A layer's render options open in a window that floats over the panes and looks like the 3D render's Render options panel** (asked for 2026-12-12: at Expert, the options used the strip at the bottom of the tab). **All options…** in a layer's editor opens it under that layer's chip, the arrow in a pane's header under the arrow. It has the panel's header (the layer's name, with a dot in its color), the four level buttons, the steps (Technique, Detail and fit, Connection, Triangles and finishing), and a foot with the settings that will not build as set, the cost chip, **OK** and **More ▾**. It is always on top, can be dragged by its header, and stays inside the page, also when a higher level makes it taller. Its hover help opens on whichever side has room. The strip under the panes is gone.
- **It is that layer's, and closing it keeps what was chosen.** Every change goes into the layer as it is made. OK, Esc or a click anywhere else (another pane, another layer, the toolbar, Compare) closes it, and a value typed and not yet entered is committed first, so the next Compare builds the layer with those settings. Measured in the browser: Passes typed 3 with no Enter, then a click on the next pane, gives the layer Passes 3. Focusing another pane or layer closes the window instead of moving it there (it moved before), and so do removing its layer and lowering the pane count past its pane. OK and Esc put focus back on what opened it; a click away leaves focus where the click was. From the keyboard the arrow now moves focus to the window's technique.
- **The window's Technique is the layer's technique picker**, the same list as its editor's less Difference. **Most accurate** (2.68.0) is at its Expert foot as in the 3D render panel: it sets that layer alone to Screened Poisson at Fit α 32, reads *Most accurate ✓* while the layer is set to it, and is grayed without MeshLab.
- **The error map by side is faint where the render and the annotations agree** (asked for 2026-12-12: the white that is close at 0.125 opacity, so the red and blue are easier to see). Each vertex's opacity is 0.125 at 0, rising evenly to solid at half the scale. The rim points fade the same way, and the legend's bar fades in its middle. Buried surface, drawn as agreeing before, is faint too. The surface is drawn in two passes, so a faint front never hides red or blue behind it: the solid part writes depth as before, and the faint part is blended over it and writes none (`render3d.js` `washMaterial`, `errorpaint.js` `signedErrorPaint`, `signedErrorAlpha`, `SIGNED_FAINT_GRADIENT`). On Inferior c943 under Original, 41 % of the surface is under 0.2 opaque and 3 % solid. The Difference map and the Report…'s pictures are unchanged.
- `tools/check_curve_averaging.py` read Smooth discs' help for "average" and "staircase", words 2.67.0's rewrite dropped. It now checks for the generated "Used by" line and what the option moves: 25 of 25.
- Tests: `tests/js/test_compare.mjs` 189 (+4: the window closing on OK, Esc and a press away with the typed value kept, its placement and the chip it gives focus back to, its Technique, its Most accurate; nine cases rewritten from the strip to the window), `tests/js/test_errorpaint.mjs` 27 (+1: the opacity and the bar). `tools/check_app.py --only compareoptions` (new, with a real mouse and keyboard): 6 of 6. `--only compareconflicts` (it reopens the window after pressing Compare, which now closes it): 13 of 13. `compare`, `comparememory`, `comparetoolbar`, `helpmovie`, `check_curve_links.py` and `check_renderdock.py`: all pass.

## 2.69.0 — 2026-12-12

### The render options' window is kept across a reload, where it was

- **Render options left in their window stay in it when the page reloads** (asked for 2026-12-12), whether by the browser's reload or the button the banner shows after the server restarts. Until now a reload closed the window and the options came back open beside the cell list. The page now leaves the window open as it goes. The window dims while the page reloads, and the page takes it back by its name as soon as it has started, so it stays exactly where it was, at its size, its page not reloaded. A browser allows that without a click: measured in Chrome for Testing with its pop-up blocker on, which refuses any window a page opens by itself (with or without an address, during or after loading) but hands a reloaded page the window it left open. Closing the tab closes the window too: the window's own page watches the tab that opened it and closes once it has gone, or once no page has taken it back within 30 s (the tab went to another site).
- **The window opens again where it last was.** Its place on the screen and its size are kept in the browser as they change, so ⧉, or the page after the browser was started again, opens it there. The outer size and place are set again as they were read, because `window.open`'s features give the size of the page in it, which the site's zoom scales. A window nobody clicked for opens only for a site allowed pop-ups. Otherwise the options open beside the cell list, the status line says the browser would not reopen the window and that ⧉ opens it, and the next page tries again. A second tab of the site leaves the options put away while the first tab's window holds them: the window says so in the browser every second. Settings → Layout clears the kept place with the rest (`renderdock.js` `windowGeometry`, `storedGeometry`, `windowFeatures`, `takesWindow`, `restore`; `static/render-window.html`).
- Tests: `tests/js/test_renderdock.mjs` +11 (20: the kept place read back only whole, the features, which tab takes the window, a reload taking back its window untouched and without bringing it forward, a new window put where the last was, a refused one opening the options beside the list, the second tab, leaving the page). `tools/check_renderdock.py --only reload` (new, 14 checks in Chromes of their own with pop-ups blocked, loading and waiting without lending the page a click as the harness's own waits do): the same window and its page kept across a real reload and dimmed meanwhile, its controls answering after, the tab closing its window, a browser started again with pop-ups blocked and allowed; the whole check 54 of 54. A headless Chrome gives every window the same size and place, so where a window opens after a restart was checked by the node tests, not on a screen.

## 2.68.0 — 2026-12-12

### Most accurate: one button for the surface closest to the annotations

- **The render options' Expert level has a Most accurate button at its foot, under Remember and Reset to default** (asked for 2026-12-12, for RC1 c9025, a Müller glia traced in 2,634 outlines: the settings that render each section as it was traced, without averaging or rounding). It sets every render option for the surface closest to the annotations, whatever it costs: Screened Poisson, Fit α 32 (the most the panel allows), the automatic Detail with no Face cap, Bridge skips 1 µm and Follow links 5 µm, and nothing that moves an annotation or smooths the surface (Smooth discs, Smooth outlines, Smooth surface, Curve links and Tube depth 0, Finish none). The options Screened Poisson does not read go back to the app's defaults, a technique's saved defaults are not used, and Clip IPL is left as it is. Like a fix offered for a setting that will not build, it only sets the controls: Apply builds it. It reads **Most accurate ✓** while the panel is set to it, and is grayed, with the reason, on a server without MeshLab, whose solver Screened Poisson uses.
- **Measured** with `sbfsem-measure` (2.66.0), the mean distance from the annotations' rims to the surface:
  - RC1 c9025: 0.018 µm, 1 piece, no outline more than 0.25 µm from the surface (115 of 2,634 more than 0.1 µm), 3.9 million triangles, 30 s on this Mac.
  - Against the settings in the request: Closed curve at Outline detail 0.035 µm with MeshLab's isotropic remesh at 0.25 µm, 0.070 µm and 260,000 triangles in 186 s; without the remesh, 0.041 µm, with 1,568 outlines more than 0.1 µm off and 285 more than 0.25 µm. Closed curve smooths its raster with a fixed 3×3×3 box before contouring, a vote across three sections that no setting turns off, so an outline that overlaps neither section beside it draws no surface. Screened Poisson at Fit α 0 (unscreened, which averages): 0.041 µm, in 20 pieces.
  - Against Screened Poisson's defaults (Fit α 4, Face cap 1,000,000): RC1 c9025 0.020 → 0.018 µm, RPC1 c262 0.024 → 0.018, Inferior c1178 0.055 → 0.043, c943 (discs only) 0.069 → 0.067, in about the same time (30, 20, 20 and 2.6 s). Follow links 10 µm instead of 5 draws the same surface on c9025; Bridge skips 0 instead of 1, a slightly farther worst point (0.318 µm against 0.298).
- Declared once, as `MOST_ACCURATE` in `render_schema.py` (`most_accurate()` fills in the rest, as `mostAccurateRender` does in the browser); `sbfsem-measure --technique accurate` measures it.
- Tests: `tests/unit/test_render_schema.py` (every option Screened Poisson reads is set, each in range; the rest are the app's defaults and the view's own; `sbfsem-measure` names it), `tests/js/test_renderpanel.mjs` (the options it writes, Expert only, the ✓, grayed without MeshLab), `tools/check_app.py --only accurate` (in the browser: hidden at Simple; from Closed curve with the MeshLab finish a click sets it and builds nothing; Apply builds c943 with it), 8 of 8.

## 2.67.0 — 2026-12-12

### Hover help per technique: what each render option does under the technique you have

- **Every render option's help now says which techniques use it, and what it does under the one the panel is set to** (asked for 2026-12-12: some options had no picture, and others named only Closed curve and Hybrid while the panel showed them under Screened Poisson too). The help opens with a line made from the same rules that show and gray the option, such as "Used by Screened Poisson, Closed curve and Hybrid.", so it can no longer name fewer techniques than show it (Curve links said "Closed curve only" and Tube depth left out Screened Poisson since 2.55.0). The general text follows, rewritten in the six techniques' names: "Cylinder", "Hybrid's discs", "the tube method" and the labels retired in 2.57.0 are gone, and a test fails if they come back. Under a technique where the option acts differently, a last paragraph says what it does there, with a number measured under it (17 options, 43 paragraphs): Screened Poisson's for Smooth discs, Smooth outlines, Smooth surface, Curve links, Tube depth, Bridge skips and Follow links (all seven read by it, through the outlines it fits), Hybrid's for Outline detail, Smooth outlines, Bridge skips and Follow links, Original's and Tube's for Passes, Decimate and Smooth discs. A grayed option shows the reason first and no technique's paragraph.
- **A movie per technique wherever the effect differs.** The help showed one movie per option, built under one technique, so under Screened Poisson, Bridge skips played Closed curve's movie. There are now 51 movies (27 before), keyed by technique, and the caption names the technique each was built under. A movie stands for another technique only where the option does the same to both surfaces: Hybrid on Temporal c118, drawn with discs alone, is its Voxel remesh build vertex for vertex, and MeshLab's Finish remeshes any surface alike ("… · Voxel remesh; the same under Hybrid"). `tests/unit/test_help_movies.py` fails when a technique that uses an option has no movie built under it or standing for it, and when a movie stands for a technique that ignores its option. Every movie was built again: four of the 27 drew the same surface in every frame. Hybrid's Join gaps looked at a gap that one field no longer leaves; its movie now shows the tie across the 22 untraced sections of Inferior c1178.
- **What the shared options do, measured under each technique** (the numbers in the helps): on Inferior c1178 under Screened Poisson, Follow links 0 leaves the two disc links across sections 916 to 935 undrawn and the cell in 7 pieces instead of 1; Smooth outlines 0.25 moves its traced soma up to 1.2 µm (0.062 → 0.083 µm from the annotations); Tube depth 0.6 moves the surface up to 0.87 µm; Curve links 1 moves it up to 0.38 µm with the fit unchanged; Bridge skips 0 changes nothing there (the traced soma skips no section) and 0.13 µm on RPC2 c774. Under Hybrid, Bridge skips counts only the traced outlines' sections, so on c774 it bridges outlines across sections drawn with discs (0.59 µm at 0), and Follow links follows only links between traced outlines (RPC1 c2628's 144100 to 144101, across sections other branches occupy). Under Original, Passes 3 instead of 1 takes Temporal c118 from 0.148 to 0.276 µm from the annotations; under Voxel remesh, Passes leaves it at 0.106 µm from 0 to 10 passes and takes the creases from 0.21 to 0.07 per µm².
- **Order is grayed under Tube**, as Passes already was: Tube is not smoothed, so smoothing first and decimating first build the same surface (Temporal c118 at Decimate 30 %, measured). Under Original they differ, by up to 0.84 µm.
- **Clip IPL's help has a drawing** (a bistratified cell cut at 0.5, what Above and Below keep) and says which side each keeps; **the technique picker's help has a movie**, the soma's top of Inferior c1178, traced outlines below and discs above, under each of the six techniques.
- Tests: `tests/unit/test_render_schema.py` (the help's first line from the schema, each paragraph under a technique that uses the option and naming it, no retired names, a view option's drawing), `tests/unit/test_help_movies.py` (every technique covered), `tests/js/test_helpmovies.mjs` (the movie a technique gets, the caption), `tests/js/test_renderoptions.mjs`, `tests/js/test_compare.mjs` (Order no longer copied to a Tube pane).

## 2.66.0 — 2026-12-12

### Render compare remembers how it was left, and annotations are each layer's own

- **Render compare sets itself up as it was left**, for each person signed in on this browser (the last 20 kept; with no sign-in, one for the browser). Kept: the pane count; each pane's layers, their techniques and every render option, color, α and box (show, surface, wire, annotations, error) and registration; the layer each pane was editing; a Difference's two panes and its pinned scale; each pane's shift box and Z range; Sync cameras; the focused pane; the pinned error scale; and the Position shift settings once changed. Not kept: the camera, a pivot, a maximized pane, the compared cell, and anything built: the layers wait, not built, for the next Compare. It is saved 0.4 s after a change and when the page closes, and restored only when nothing in the tab has been changed and nothing compared yet. The options go through the render panel's clamp, a technique the app no longer offers opens as Voxel remesh, an option it no longer has is dropped, and a saved state the page cannot read is ignored. Settings → This browser lists it as *Render compare settings* (`sbfsem:compare-settings`). The rules are `comparesettings.js` (new, pure).
- **The annotations are a box in each layer's editor**, beside *error*, where they were an overlay per pane added from the **+** menu, with a chip of its own. Each layer draws the annotations of its own copy of the cell, so two layers on two registrations draw each theirs (the overlay drew the first layer's); hiding the layer hides them, the pane's Z range cuts them, a Difference has none, and a fetch that fails clears the box and offers Retry. **+** now adds a render layer at once: its menu held only that and the overlay.
- **The toolbar's Annotations toggle is gone**; Error stays, on its own.
- Tests: `tests/js/test_comparesettings.mjs` (new, 10), `tests/js/test_compare.mjs` (185 of 185: the annotations per layer, the settings into a fresh view and back, the save's timing, restored annotations drawn at the first Compare), and `tools/check_app.py --only comparememory` (new: sets Render compare up through the page's controls, reloads and reads what came back); comparememory and comparekeys 15 of 15, compare and comparestate 20 of 20, comparetoolbar 10 of 10.

## 2.65.0 — 2026-12-12

### Viking's polygons are drawn as traced outlines

- **A polygon annotation (Viking `TypeCode` 4) was drawn by no technique that draws outlines.** Viking has two traced shapes: a closed curve (`TypeCode` 6, which it smooths with a curve fit) and a polygon (4, straight edges; Viking's `LocationType`, `AnnotationInterfaces/LocationType.cs`). The loader read 6 alone, as MATLAB's `GeometryOData` did, so Closed curve, Hybrid and Screened Poisson left every polygon out, the cell panel counted it as neither a disc nor an outline, and the measurements took its stored radius for a disc. Found on RC1 c9025 (Location 1475124 on section 251). Viking holds 881 polygons in RC1, 293 in Cped, 158 in RPC1, 85 in Temporal, 17 in RPC2, 5 in RC2, 1 in Nasal and none in Inferior. A polygon is now a traced outline wherever a closed curve is: the loader reads both (the outline table's `TypeCode` says which), the three outline techniques draw it, the panel counts it with the traced outlines (so a cell of polygons opens under Closed curve, and its note says Voxel remesh draws them as discs), the annotation layers, the Section view, the annotation wireframe and the Position shift layer draw its outline, and the measurements hold the surface to that outline. Its edges are drawn straight, never splined into a curve. MATLAB departure: DEVIATIONS.md §5.19.
- **Measured** (`sbfsem-measure`, offline, before and after; the "from the annotations" numbers score both surfaces against the same targets, the polygons as outlines):
  - Cped c934 (59 polygons, 1 closed curve): Closed curve and Hybrid built nothing; now 17,260 triangles in 1 piece, 0.031 µm from the annotations (largest 0.73). Screened Poisson: 200 → 43,914 triangles, the annotations to the surface 5.14 → 0.057 µm.
  - RC1 c9027 (753 polygons, 505 closed curves, 15 discs): Closed curve 62,158 → 115,416 triangles, 0.496 → 0.177 µm from the annotations, largest 7.84 → 2.43 µm, the polygons' rims 2.87 → 0.16 µm from the surface; Hybrid 0.408 → 0.160 µm, largest 7.24 → 2.36; Screened Poisson 14 pieces → 3, 0.192 → 0.024 µm, largest 5.83 → 0.66, the polygons' rims 1.76 → 0.020 µm. Closed curve is 17 pieces where it was 15: polygons linked to nothing are pieces of their own.
  - RC1 c9025 (11 polygons among 2,623 closed curves): Screened Poisson 2 pieces → 1, largest distance 0.36 → 0.27 µm (`sbfsem-measure` says 1.20 → 0.27: its 1.20 was 1475124 scored as a disc), the polygons' rims 0.069 → 0.025 µm (largest 0.36 → 0.11). Closed curve and Hybrid add 284 triangles; 1475124's rim is 0.180 → 0.127 µm from Closed curve's surface. Nine of the eleven are 0.01 to 0.17 µm², a pixel or two at Outline detail's 0.25 µm, and eight of them stay more than 0.5 µm from Closed curve's surface (0.73 to 1.72), where Screened Poisson reaches all eleven.
  - Voxel remesh builds the same surface, byte for byte, on all three: it reads every annotation, a polygon included, as a disc of its stored radius, as before. Its numbers move only because the polygons are now measured by their outlines (c934 0.053 → 0.366 µm, c9027 0.585 → 0.586).
- **Every stored surface is built again once**: how annotations become geometry changed, so `GEOMETRY_VERSION` is 8 (CLAUDE.md ground rule 12). The live registration moves a polygon by its X/Y, which is its centroid as a closed curve's is (the 1,007 polygons cached from six volumes, to 1e-10 px); before, it went through its mapped shape, and a polygon without a `MosaicShape` did not move. When the loader must ask Viking for the outlines (a list without their shapes), the closed curves are asked as before, and the polygons only when the cell has one.
- Tests: `tests/unit/test_polygons.py` (new, 15: the numbering, straight edges, the loader's reading and its queries, the panel's counts, the measurement's targets, the wireframe and a raster of polygons), a polygon case in `test_registration.py`'s outline move (fails on the old code), and `tests/js/test_slice.mjs` and `test_shifts.mjs` (a polygon is its outline, not also a disc; both fail on the old modules).

## 2.64.0 — 2026-12-12

### Screened Poisson plans its detail without Tube depth's slices

- **A Screened Poisson build with Tube depth on was solved coarser than its Face cap allows** (found measuring the user's settings on 2026-12-12; the user's "fix it here"). The detail is coarsened until the surface would fit three times the Face cap, and the surface is priced from the outlines' perimeters. Tube depth adds a slice of each link's tube on every section the link reaches, over the outlines already there, and every slice was priced again. On Inferior c1178, Tube depth 0.66 µm took the outlines from 6,983 to 34,640 and the area priced from 4,664 to 18,332 µm², while the solver drew 4,276 µm². The detail went from 0.078 to 0.133 µm (c4555 0.062 to 0.126, c8232 0.057 to 0.117). The plan now leaves the slices out (`ClosedCurveAnnotation.depth_slice`, read only by `poisson.plan_detail`), so it is the plan the cell gets with Tube depth off. Measured with Tube depth 0.66, before and after: c1178 706 k → 1 M triangles, 4 pieces → 1, 0.135 → 0.120 µm from the annotations (annotations to surface 0.101 → 0.084), 15 → 29 s, 634 → 1,111 MB; c4555 3 pieces → 2, 0.174 → 0.171 µm, 16 → 30 s; c8232 0.176 → 0.174 µm, 15 → 31 s. The cost chip and the build gate price the same plan. Most of what Tube depth adds to the distance is its own wider surface, not the plan: the user's settings of the morning (Smooth outlines 0.25, Curve links 1, Tube depth 0.66) are 0.141 µm from c1178's annotations now (0.148 before; 0.072 at the defaults).
- **Only these surfaces are built again**: a Screened Poisson build with Tube depth on gets `poisson-plan:depth` in its key (`facade._poisson_plan_token`), so the surfaces stored under it before are not served. With Tube depth off nothing is flagged and the plan is the same computation, so every other surface keeps its key, and `GEOMETRY_VERSION` stays.
- Measured, not changed: the perimeter sum misprices the surface without Tube depth too, since a disc's circle inside its link's run is counted twice. It priced 1.09 to 1.61 times the area drawn on c262, c1178, c4555, c8232 and c943, and 0.83 times on RPC1's Müller cell c2628. That cell's default build draws 3.63 million raw triangles against a budget of 3 million. Each section's united outline counts too little (0.57 to 0.90 of the area drawn), and its perimeter times the section thickness plus the area that changes between neighboring sections counts too much (1.18 to 2.21). A better estimate would change every cell's default build, so it waits for the render defaults sweep (`docs/context/render-sweep-plan-2026-12-12.md`).
- Tests: `tests/unit/test_poisson.py` (the slices left out of the plan, and the key only for Screened Poisson with Tube depth).

## 2.63.0 — 2026-12-12

### Render compare's error map by side, and the annotations as thin black lines

- **The error map is red where a render is too big and blue where it is too small** (asked for 2026-12-12: "red where the wireframe surface is too big relative to the annotations, blue where it is too small"). It was gray to amber to red by distance alone, so a fat render and a thin one looked the same. The annotations are now taken as a solid: every disc and traced outline filled, half the gap between annotated sections thick above and below its plane. A vertex outside it is too big by its distance to it; a vertex inside it is too small by its distance to the nearest point outside, found in its own section (the rim) and walked through the sections above and below until they are farther than that (`meshdiff.signed_vertex_error`). The rim points carry the side the enclosure test already gave them: red where the render encloses the rim, blue where it stops short. Light gray is the old ramp's zero, so a surface that is right still reads on the dark viewport; the pinned scale is now both ends.
- **Surface buried inside the render itself is gray and not scored** (`meshdiff.buried_vertices`, the deviation's hidden-surface test at the vertices). Measured on Inferior c8232, a render built of pieces buries a third to a half of its surface: 45 % under Original and 30 % under Tube, against 0 % under Voxel remesh, Closed curve and Screened Poisson. Under Original, 63 % of the area that would have been too small was buried. A sample of 2,000 vertices is tested first, and the rest only when 1 % of the sample is buried, so a one-sheet render pays 0.1 to 0.7 s for it.
- **The legend says how much of the surface you can see is on each side**: the share too big and its mean distance, the share too small and its mean, the share within ± half the gap between annotated sections (the error a perfect render still shows), and the share buried. The old numbers follow on a second line. On c8232, Voxel remesh is too big on 77 % of its surface (by 0.21 µm on average), too small on 3 % (0.08 µm), within on 20 %. Original is too big on 54 % (0.52 µm), too small on 34 % (0.75 µm), and 44 % of it is buried. Screened Poisson is too big on 66 % (0.10 µm) and too small on none.
- **The toolbar's new Annotations toggle draws the annotations in every pane** (asked for: "super small, very little transparency, and black"). It sits over the Error toggle, so the two take the width of one and the status text still fits beside the controls in a 1920 px window. The annotations overlay, in a pane's + menu as before, is now black lines one pixel wide at any zoom, 0.95 opaque, through the surface (`comparelayers.js` `DISC_COLOR`, `DISC_OPACITY`). It was blue bands, the blue the error map now uses for too small. Black shows on a surface, not on the dark background around it.
- **The Report…'s error pictures, color bars and addendum use the same red and blue**, and each rendering's page adds its too big, too small and buried shares.
- The result of `mesh-deviation-job` adds `vertex_signed_um`, `rim_signed_um`, `signed_scale_um` and `signed` (`tolerance_um`, `too_big_share`, `too_small_share`, their means, `mean_signed_um`, `hidden_share`). A result without them is painted as before. The sides cost the largest map most: Inferior c1178 under Screened Poisson (500,000 vertices) takes 15.1 s on this Mac, 4.8 s of it walking the sections, which ask a per-section index of the annotations rather than searching all of them (`meshdiff._SectionCover`; under Original the walk had taken that map to 20.4 s, and now 5.8 s). c8232's maps take 0.8 to 4.2 s in all.
- Tests: `tests/unit/test_meshdiff.py` (65 in all: a disc column, a cone, a square outline, fat and thin balls, a matching cylinder, a buried ball), `tests/unit/test_measure_jobs.py` (the result's new fields on c943), `tests/js/test_compare.mjs` (181: the colors, the legend, an older server's result, the Annotations toggle), `tests/js/test_errorpaint.mjs` (26: the ramp), `tests/js/test_comparelayers.mjs`. Browser: `tools/check_app.py --only compare` 11 of 11, `comparestate,comparereport` 28 of 28, `comparetoolbar` 10 of 10.

## 2.62.0 — 2026-12-12

### Hover help keeps its picture in the render options' window, and Follow links µm has one

- **A render option's movie is drawn smaller in a small window instead of being dropped** (reported 2026-12-12 from the render options' own window: Smooth surface µm's help showed text only, and Follow links µm had no picture). When a help with its movie was taller than the window, the help dropped the movie at once and showed only the text. It now tries the picture at 85, 70 and 55 % of its width, centered, before dropping it, and drops it only when even the smallest will not fit with the words. In the window, about 400 × 1,190 px, Smooth surface µm's help (2,383 characters) lost its movie and now keeps it at 70 % (1,148 px tall). At 400 × 820 Smooth outlines µm keeps its movie too. Smooth surface µm, Smooth discs ×r and Tube depth µm still show text alone there, because their words alone nearly fill the window. A help that fits as it is stays as before: every other option's help, in the page and in the window, measured the same before and after (`helpmovies.js` `MOVIE_SHRINK`, `setMovieWidth`; `helphover.js`). Fit α's help showed its movie in the window before this change and still does.
- **Follow links µm has a movie**: Inferior Monkey c1178's two disc links across the 22 untraced sections 916 to 935 (1.98 µm in Z), from above, under Closed curve at Outline detail 0.1 µm. At 0 the process stops on either side of the gap. At 5, the default, each link is drawn through it and the pieces join (1,094,596 → 1,108,520 triangles; 0.069 → 0.070 µm from the annotations). It was made by `tools/help_movies.py curve_link_bridge_um`, and the other movies are unchanged.
- Tests: `tests/js/test_helpmovies.mjs` +1 (the sizes are tried largest first, a picture is drawn smaller and whole again, nothing to size is a no-op). The window's helps were measured in headless Chrome for Testing at 400 × 1,190 and 400 × 820 under Closed curve and Screened Poisson, before and after.

## 2.61.0 — 2026-12-12

### Render options opens beside the cell list, like Display & context

- **The toolbar's Options button reads "▸ Render options" and opens the render options as Display & context opens**: just right of the cell list, rising from the toolbar over the view (asked for 2026-12-12). It is Display & context's button, its markup and style: the same size, padding and font, and the same ▸ on its left, which turns ▾ and lights the button while the options are open there; a second click puts them away. They had been docked at the bottom of the left column, under the cell list, since 2.56.0, with a bar to share the column with the list; the list has the whole column again.
- **⧉ beside it opens the render options in a window of their own** (the window of 2.56.0, `static/render-window.html`), or brings the window to the front; it is lit while the window is open. ⧉ and ⇤ in the options' own header work as before.
- **Render options and Display & context are open one at a time**: opening either puts the other away (`app.js` `setPanelOpen`, `renderdock.js` `hide`). With the options in their window, Display & context opens beside it as usual, and Render options brings the options back into the page.
- **Closing the options' window puts them away**, where it docked them before: opening over the view, they would have covered it, and closed Display & context, at a window closed to be rid of them. A page reloaded while the window is open brings them back open beside the cell list. Whether they are open or put away is kept in this browser (`sbfsem:render-panel`); a first visit, and the first load after this release, start with them put away, as Display & context starts.
- **Neither panel climbs over the tabs in a small window.** Both are as tall as their contents up to 72 % of the window; at 1024 × 640 the toolbar wraps into three rows and leaves the view 392 px, and the 461 px panels covered the tab bar. They now stop at the view's top (`--panel-room`, measured from `#viewport`).
- Nothing else about the render options changed: their controls, levels, steps, Remember and Reset, Apply, the hover help beside them and the window behave as before. `tools/check_renderdock.py` checks the new placement, both directions of one-at-a-time, the toolbar's ⧉ and the window closed by the person (40 of 40; its `docked` section is now `beside`); `tests/js/test_renderdock.mjs` (9) the stored state, the shared ▸/▾ and the moves between the page, the window and put away.

## 2.60.0 — 2026-12-12

### Three render audit bugs fixed, and a fourth guarded

The render audit of 2026-12-11 (`docs/context/render-audit-2026-12-11.md`) listed four bugs found in passing.

- **A cell drawn with other settings because its own failed lost that on a reload.** The session and a saved workspace kept only the settings it was drawn with, so after a reload, a restore or Open the cell looked as though it had asked for them: no `auto` mark, a ◆ instead, no reason, no **Build as I set it**, and the settings it asked for were gone, so new annotations were not built as asked. The session now keeps what the cell fell back from, why, and which annotations it was found on (`state.js` `savedFallback`, `annotationsMark`). Restored onto the same annotations, the cell keeps the fallback and its mark. Restored after they changed, it is built as it asked. A cell that falls back a second time still asks for its first settings. On 2.59.0 the browser check fails both the save and the reload; on 2.60.0 it passes both.
- **A synapse type's markers were asked for again on every redraw of the cell.** Showing the skeleton, hiding it, or any other change that redraws a cell's extras waited on the server for every shown type. The markers are now kept with the outlines, annotations and skeletons the tab already keeps, by the state of the copy they are of (`askSynapseMesh`), and weighed as a surface is (`appcore.js` `extrasWeight`). On c943, with its two synapse types shown, the skeleton shown and hidden asked for markers 4 times on 2.59.0 and none on 2.60.0. A new size, shape or a flattened IPL asks again.
- **Open did not check a workspace's version.** A document from a newer build was opened as far as the page understood it, with nothing said. Open now refuses one, says *was saved by a newer version of this site (workspace version 2; this page reads 1). Reload the page, then open it again*, and leaves the cells on screen (`appcore.js` `workspaceProblem`). It also names a document of another kind instead of opening it.
- **A traced annotation stored as two separate outlines (a MULTIPOLYGON) would draw only the first**: the second would be read as a cut-out of the first. None of the 61,982 traced outlines cached here from all eight volumes is one; the 3,378 further rings among them are all holes inside their outline, which are read correctly. Reading two outlines in one annotation would change how every outline method stores its rings (17 places in 11 files), so the server now logs such an annotation by Location and section instead (`wkt.py` `outline_parts`). No surface changes, so `GEOMETRY_VERSION` stays.
- Tests: `tests/js/test_state.mjs` (15: the saved fallback, same and changed annotations, saves from before), `tests/js/test_session.mjs` (5), `tests/js/test_appcore.mjs` (49: the version check, the markers' weight), `tests/unit/test_io.py` (the two-outline log). Browser: `tools/check_app.py --only auditbugs`, 7 of 7 on 2.60.0. On 2.59.0 it passed 3 and failed 4: the fallback's save and reload, the markers asked again, and the newer workspace opened.

## 2.59.0 — 2026-12-12

### Render compare's options follow the 3D render panel

- **A pane's options panel shows the 3D render panel's options, in its order and at its level** (asked for 2026-12-12: "make sure Render compare is updated alongside our change in render options"). Since 2.56.0 the 3D render panel showed its options by step and level (Simple, Standard, Advanced, Expert); Render compare's panel still showed every option a technique reads in the old row order (Passes and Decimate first, Detail µm and Face cap last), and kept Finish, Order and the two bridges' reaches in its More menu. Now the row has the four level buttons, and they are one setting with the 3D render panel's: picking a level in either changes both, and the browser keeps it. The options follow the 3D render panel's steps; an option set away from its technique's default shows at any level, tagged with the level that holds it; a note after them says what the levels above would add (Clip IPL, which a pane never has, is not counted). The More menu holds the six bridges only. At Simple a Voxel remesh layer shows Detail µm, Passes and Envelope σ, and a Screened Poisson layer at Advanced shows the thirteen options the 3D render panel shows there, with *1 more at Expert*.
- **The technique list is grouped as the 3D render's** (Smooth; Held to the annotations; MATLAB), then Custom… and Difference.
- **A Hybrid layer is built as the 3D render builds Hybrid for the compared cell**: the one field, but a blood vessel's discs as Adaptive ring + Taubin tubes (`hybridPathwayFor`). A pane picked as Hybrid had built the one field for a vessel too, which takes 11 minutes and more on RC2 c1 where the tubes take seconds.
- **A Face cap of 1,000,000 reads in full**: the box was 66 px in the 3D render panel and 54 px in a pane, and showed it as "10000". Both are 86 px.
- `renderpanel.js` `levelPlan` takes the options a panel offers (`offered`), so a panel that leaves one out is not told of it. Tests: `tests/js/test_compare.mjs` (178: the groups, the order, the levels and their buttons, a raised option at Simple, Hybrid on a vessel and then on a cell that is not), `tests/js/test_renderpanel.mjs` (13: the offered options). The compare sections of `tools/check_curve_averaging.py` (7 of 7) and `tools/check_curve_links.py` (10 of 10) now press the pane's own Expert button, and check that the 3D render panel's level follows.

## 2.58.0 — 2026-12-12

### The skeleton can be drawn through the surface

- **The Skeleton section has Through the surface, as the Annotations section has** (asked for 2026-12-12, for a cell at 100 % opacity). Ticked, the skeleton is drawn over the surface whatever is in front of it, so it shows inside an opaque cell, and a click there selects it; as lines and as tubes (whose near side only is drawn then, since nothing sorts their faces). Off by default, so every cell looks as it did; kept per cell with the session, in a Look and in Undo.
- **A click no longer selects a skeleton line, or any other line or ring, that an opaque surface hides, off the middle of the view.** In perspective, `candidatesAt` measured the surface along the ray and everything else along the view: off the middle the ray is longer by 1/cos of the angle, so the surface hid only what lay more than its depth times (1/cos − 1) behind it, 2 to 3 µm at a whole cell's zoom. On c943 at full opacity, a click at 35 of 40 points where the surface covers the skeleton named the hidden skeleton; now all 40 name the surface. The pick readout already measured both along the view; orthographic views are unchanged (the cosine is 1).
- Tests: `tools/check_renderer.py --only skeleton` (new, 6: lines and tubes behind an opaque sheet, hidden and depth tested by default, drawn and clicked through, kept at opacity 1.00, back again), `tools/check_app.py --only skelthrough` (new, 7 on c943 at full opacity: the box, the clicks both ways, the session, Undo), `tests/js/test_state.mjs` (the default, nothing fetched). The full renderer check 229 of 229; the app's pick sections (hover, locate, pivot, flatten, narrow, keys, comparepivot) 139 of 139; `check_contextmenu.py` 132 of 133, its triple-click count at a whole cell's zoom failing the same way on 2.57.0 (flaky there too).

## 2.57.0 — 2026-12-12

### Six techniques, and the controls that go with them

- **The app now offers six techniques in three families, not fourteen:** Smooth (Voxel remesh, the default), Held to the annotations (Screened Poisson, Closed curve, Hybrid) and MATLAB (Original, Tube). This follows the render audit's section 7 (`docs/context/render-audit-2026-12-11.md`). Production's access log for 2026-11-28 to 2026-12-12 had 708 render requests from 14 browsers: Voxel remesh 429, Closed curve 205, Hybrid's one field 59, Screened Poisson 10, Hybrid/Original 3, and none for any of the others. The 23 saved workspaces name the others only in saves of 2026-08-29 to 2026-09-09.
- **Retired from the pickers, Render compare and the help movies:** Voxel remesh orig, Wrap, Adaptive + Taubin, Convolution, Ultraliser, and the three Voxel remesh + MeshLab techniques. Measured on c943, c106, c262 and c1178, Voxel remesh orig sat 0.01 to 0.07 µm closer on the outside. It also buried 22 to 58 % of its area inside itself, and had 5 to 18 times Voxel remesh's creases. Ultraliser came within 0.003 µm of Voxel remesh on both disc cells. Convolution was the widest of all (0.27 to 0.31 µm), and Voxel remesh + MeshLab Poisson returned its input (c262 0.260 → 0.260 µm). The library, the API and `sbfsem-measure` keep all fourteen.
- **What names a retired technique loads as Voxel remesh, with a one-line note saying so.** That covers a restored session, a workspace, a Look, a remembered or attached render, and this browser's startup default. Examples: "Wrap (cube fit) is no longer offered: loaded as Voxel remesh", or "MeshLab's Poisson finish is no longer offered: loaded as Original (MATLAB)". The startup default is rewritten once.
- **Hybrid is always the one field** (discs and traced outlines as one surface, `hybrid`/`voxel2`): Hybrid under any other pathway loads as it. On RPC1 c262 the old side-by-side Hybrid was 106 bodies; the one field is 1. Blood vessels keep their discs swept as tubes (`adaptive_taubin`), and that now reads "Hybrid" in the picker too (it read "Custom…").
- **MeshLab's isotropic remesh and quadric decimation are now a *Finish* of any technique** (Expert level, Triangles step), not techniques of their own. Its Poisson finish is retired. The Finish help movie was built again (c118, Voxel remesh): none 400,000 faces and 0.106 µm from the annotations, isotropic 49,981 and 0.118 µm, quadric 100,000 and 0.115 µm.
- **The render panel has 25 controls, not 38.** Eleven were read only by the retired techniques: Ring detail, Wrap's four, Kernel R/d, Ultraliser's four and MeshLab depth. They have no control, but the API still takes them. Method and Pathway are still built and read; the technique picker sets them, so they are never shown. A build that fails on its technique now marks the technique picker instead. Under Closed curve and Screened Poisson, the knobs of the disc methods are hidden rather than greyed out (Envelope σ, Join gaps, Detail µm, Face cap, Junction fillet, Exact tubes).
- **One name for one idea; the keys are unchanged:** Detail µm (was Fine voxel), Outline detail (was Voxel) and Join gaps µm (was Tie gaps ≤ and Join bodies µm). Notices and fixes follow: "Detail 0.03 µm will be built coarser…", "Outline detail 0.011 µm", "Join gaps off, Outline detail 0.009 µm".
- Unchanged: the library's and the API's MATLAB defaults, `GEOMETRY_VERSION`, and the surface of every kept technique (only `method` and `pathway` differ, across 5,000 random option sets run through the render options' normalizer).
- `sbfsem-measure`'s default technique is now `voxel2`, and its `hybrid` is the one field, as in the app. The old pieces are `--technique voxel --set method=hybrid`.
- Tests: the node tests for the render options, the panel, the fallbacks, the conflicts, the estimate, the state, Render compare and its report follow the six, the labels and the load rule, and add one for the load rule and its notes. `test_render_schema.py` checks the retired fields, the carried pair and the six; `test_help_movies.py` checks that no movie is of a control the panel never shows. The browser checks follow: `check_app.py`, `check_dropdowns.py` (the technique picker is its long select now) and `check_renderdock.py`.

## 2.56.5 — 2026-12-12

### Stop ends an error map or a difference that is measuring

- **2.56.4 stopped a job's build, but an error map or a mesh difference that had begun measuring still ran to its end** (a 7-million-triangle error map takes 11 to 13 minutes of one CPU on the server). Measured first, on this Mac: an error map of Inferior c1178 (400,000 triangles) takes 12.1 s, most of it the distance from each vertex and sample to the traced outlines (5.7 and 3.1 s), in about 8,400 progress reports, the longest stretch between two 0.43 s; a difference of c1178's Voxel remesh against its Hybrid, both ways and with the annotations, takes 14.2 s, the longest stretch 0.48 s. Every progress report of a measurement (`meshdiff.py`: the blocks of points against the discs and the outlines, the enclosure and hidden-surface tests, and the stages between them) is now also where it stops when asked, so a stopped measurement ends within about half a second here, and nothing of it is kept.
- **A measurement another request waits on keeps going**, as a build does: an error map, a deviation summary and a difference are each made once for everyone asking (`_cached_deviation_map`, `_cached_deviation`, `_cached_difference`), and one request's Stop ends the work only once nobody else waits for it.
- Tests: `tests/unit/test_build_stop.py` gains 3 (an error map stopped after its first block and measured whole when asked again, a difference stopped in its enclosure test, an error map another request waits on finishing for both).

## 2.56.4 — 2026-12-12

### Stop ends a build the server has already started

- **The page's Stop, and a cell's ✕, let go of a build but did not end it once the server had started it** (the user's restore of 2026-12-12: Screened Poisson builds the page had stopped waiting for ran on for 20 minutes and kept the server's four vCPUs busy whatever the page did). A cancel stopped a queued job only; a running one ran to its end in its build process, and its result was cached. Now a running job is asked to stop by the last request waiting on it, and stops at its next step, in its build process too, and nothing of it is cached. On a dev server of this tree: Inferior c8232's Screened Poisson job, stopped 1 s into the solve, ended `cancelled` 0.33 s after the DELETE with its MeshLab child gone; a Voxel remesh of c1178 at a 2 million Face cap, stopped at block 533 of 7,543, 0.27 s after it. The same render asked for again is a new job, and built whole (22.5 s).
- **Where the time goes, measured first** (this Mac, in one process, each stage from its first report to the next): Screened Poisson c8232 21 s, of which the MeshLab solver child 17.4 s, sampling 1.9 s and decimating 1.4 s; Voxel remesh c1178 5.5 s at the app's default and 12.9 s at a 2 million Face cap, contouring 3.7 and 8.9 s of it in 2,133 and 7,639 blocks, the longest stretch without a report 1.2 s; Hybrid c1178 5.9 s, the same shape. So the solver child is killed, polled every 0.25 s while it runs (`meshlab._child`; its pipes are fed and drained by a thread of their own), a build waiting for a core stops waiting, and every build checks between its stages, blocks, pieces, tubes and decimation chunks (`progress.check_stop`, in `cylinder.py`, `unify.py`, `volume.py`, `decimate.py` and the facade). A build in a build process hears the stop through a file the service writes in the temporary directory they share (`facade._ask_stop`, `_await_build`); looking for it costs 1.4 µs, about 10 ms over the 7,639 blocks of a 12.9 s build.
- **A build another request is waiting on keeps going.** Two tabs on one job were already covered by the job's count of the requests waiting on it. Two jobs that make the same surface (a render and an error map of it, or the same cell in two views with different cuts) share one build in the facade, and a stop asked by one now ends it only once nobody else waits there (`progress.unstoppable_while`); a request that is itself stopped while it waits leaves its place. A stop is not a failure handed on to them: the next in line builds the surface itself.
- **A stop is a `BaseException` now, as `KeyboardInterrupt` is**, so no `except Exception` on the way out (a chunk kept undecimated when its decimation fails, a fallback) can take it for a failure and finish the build without the step, to be cached as if whole.
- Tests: `tests/unit/test_build_stop.py` (new, 14: a running build of each kind stopped by the last request and not by the first, one with no step left running to its end, the same render asked again after a stop being a new job, a wait for the cores stopped, a stopped build leaving nothing in memory or on disk and no stop file in this process and in a build process, a Voxel remesh stopped after its first block, a stop reaching a build process while it contours, a build another request waits on finishing for both, a build whose waiters all stopped stopping, a stop withdrawn reaching the build process); `test_meshlab.py` gains a stop killing the child within a poll, 40 MB each way through the pipes while it looks, and a stop being no MeshLab error, and runs real stand-in children where it patched `subprocess.run`.

## 2.56.3 — 2026-12-12

### The render options' own window answers the pointer where it is

- **In the render options' window of its own, the pointer acted on controls away from where it was** (the user, 2026-12-12: hovering or clicking in the popped-out options highlighted or clicked another row). The window was built inside the blank page `window.open` gives a new window (`about:blank`), which never loads a document of its own. Measured in Chrome for Testing 148, it differed from the page in two ways: it laid out in quirks mode, not standards mode, and with the site zoomed to 80 % the page drew at 0.8 and the window at 1.0. The offset itself was not reproduced here: pointer events sent through DevTools are given in the window's own coordinates and land on the right control in the old window and the new. The window now opens on a page of this site, `static/render-window.html`, with a doctype, so it is made like the page: in standards mode, at the site's zoom, and with its document created after the window is placed. The options move in once that page has loaded and are hidden in the main page until then. If the page has not loaded after 15 s, the options dock again. A reload of the window brings them back to it.
- `tools/check_renderdock.py` checks that the window is that page in standards mode, and a new section, `zoom`, opens it with the site at 80 %: the window is drawn at the page's zoom, and a pointer sent to the technique picker lands on it. 32 of 32.

### Bridge skips µm has a movie in its hover help

- **Bridge skips µm's hover help had no picture.** Its movie is RPC2 c774 where a thin traced process ends on section 731 and a wider traced body starts on 733, with section 732 skipped and no link across it: two pieces with no bridge, one at 1 µm. c1178, where the other Closed curve movies are, has no skip for a bridge to fill (its discs stand on every section, the 916–935 hole included), and c262's two skips are already crossed by links. `tools/help_movies.py curve_bridge_um` builds it.


## 2.56.2 — 2026-12-12

### Screened Poisson builds take turns at the cores

- **Two or more Screened Poisson builds at once took twenty minutes each instead of about one** (the user's restore of four Inferior cells, 2026-12-12: M2 ipRGCs c8232 and c4555 took 1,207 and 1,197 s side by side; c8232 alone takes 65 s on the server). MeshLab's solver runs on OpenMP, whose idle threads spin while they wait for each other, and each solve asked for four threads on the server's four vCPUs. With two to four solves at once their threads outnumbered the cores two to four times, and each build burned 36 CPU-minutes spinning, where one alone needs about three. The box itself was fine: no CPU steal, no memory pressure. Measured on this Mac with c8232's own solve: 17 s on 4 threads, 61 s on 16; four solves of 4 threads at once 42 s, four of 16 not done after 10 minutes. Letting idle threads sleep instead (`OMP_WAIT_POLICY=PASSIVE`) made one solve 3.2 times slower (55 s), so it was not used.
- **Now a solve holds one core per thread, from lock files every build process shares, and waits while none is free** (`meshlab._cores`). The card says *waiting for the cores: another cell's Screened Poisson solve is using them* until it has some, then *solving the screened Poisson equation* again. A solve that starts beside another takes the cores left, at least one. The lock files are let go when a build's process ends, however it ends. The same surface comes out: four c8232 solves through the gate on a pretend four-core machine drew 1,792,186 triangles each and finished at 20, 38, 40 and 72 s, never more than four threads at a time.
- **The MeshLab Poisson finish asked for MeshLab's default of 16 threads on any machine.** It now asks for the same threads as Screened Poisson and goes through the same gate.
- **A cell hidden while its surface was still building left its points on screen.** The annotations drawn as points while a slow build runs are kept under a key of their own, so the cell's eye did not reach them: after a restore with every cell hidden, two clouds of points stayed. They now hide and show with the cell, and points that arrive for a cell already hidden are drawn hidden.
- Tests: `tests/unit/test_meshlab_cores.py` (new, 8: the cores a run gets, a second run taking what is left, waiting and saying so, letting go after a failure, no lock files without a place for them, and the threads named to the solver and to the MeshLab finish). Browser check: `tools/check_app.py --only waiting` gains the eye hiding and showing the points of a cell whose first build is held.

## 2.56.1 — 2026-12-11

### Find's results close

- **Find's table stayed open once a search had run: nothing closed it short of switching volume** (the user's request). Now three things close it and put Find back as it was before the search: the **✕** beside the Label menu (which also empties the box and leaves the cursor in it), **Esc** in the search box, and an **empty box**, whether emptied by hand or with the box's own ✕ in Chrome and Safari. Deleting part of the term keeps the table. "No matches" closes the same way.
- **Only the last search asked is shown.** A search still out when the results are closed is dropped when it answers, and so is an earlier search that answers after a later one; before, the slower answer replaced the newer rows.
- Browser check: `tools/check_app.py --only find` (new), 12 of 12 against this tree: the ✕'s place beside the Label menu in both themes with the cell list at its narrowest (300 px), each way of closing, and both late answers, held back in the page. With the last-search guard taken out, the two late-answer checks fail (10 passed, 2 failed). Checked by hand in the browser pane too, with real clicks and keys.

## 2.56.0 — 2026-12-11

### The render options dock under the cell list, or open in a window of their own

- **The render options left the strip above the toolbar for the bottom of the left column, under the cell list, and open in a window of their own with ⧉** (layout A of the render audit, `docs/context/render-audit-2026-12-11.md`, the user's choice). A bar between the list and the options sets how much of the column each gets. In the window the options are the page's own controls, moved there and back (`static/js/renderdock.js`): a setting typed there is the page's, Apply there rebuilds in the page, and the hover help with its movies shows there. ⇤ in the window docks them again, and so does closing it. A page reloaded while the window is open closes the window, and the options come back docked, since a browser blocks a window a page opens by itself. ✕ puts them away and **Options** in the toolbar (the ▲ arrow before) brings them back. Docked or put away, their height and the level are kept in this browser.
- **A header names whose settings they are:** *Render · c262 · rpc1* for one ticked cell, *Render · 3 cells*, or *Render · next load* when none is ticked and they seed the next load.
- **Four levels, each only adding rows: Simple, Standard, Advanced, Expert** (`LEVELS`, `PANEL_LAYOUT` in `render_schema.py`, the one place a knob is declared). Simple is the technique and what decides its detail and fit; Standard adds joining, moving and the triangle budget; Advanced adds Method and Pathway themselves, each technique's own tuning, and the settings the technique ignores, grayed with the reason; Expert adds MeshLab. On Inferior c943 under Voxel remesh the four show 3, 9, 15 and 16 options. On RPC1 c262 under Closed curve they show 1, 7, 15 and 16. A setting away from the technique's default shows at any level, tagged with the level that holds it, so a level never hides what is set; a line says what the levels above would add. A first visit starts at Simple.
- **The steps run in the order a surface is made:** Annotations (what the cell was traced with, and a warning when the technique draws traced outlines as discs), Technique, Detail and fit, Connection, Triangles and finishing, View. A step with nothing to show at the level folds away. Bridge skips µm, Follow links µm and Clip IPL left the More menu for their steps; More holds only actions.
- **The techniques are grouped by family in both pickers:** held to the annotations, smooth, smooth and finished in MeshLab, MATLAB (`FAMILIES`, each preset's `family`). **The toolbar's picker now applies a technique to the ticked cells at once whether the options are open or not**; before, it only set the panel while the panel was open, which with the panel docked would have been always. The options' own picker sets the panel, for Apply.
- **A render of a cell's own is marked ◆, in the header and in the cell's row, and can be remembered or reset.** A cell's default is its attached render, else this browser's startup default, seeded for its annotations; a cell drawn with anything else is marked, and the mark's hover names what differs. **Remember for c262** keeps the ticked cells' current render in this browser (`sbfsem:cell-renders`, keyed by volume and ID), and later loads start from it, before an attached render and the startup default. **Reset to default** forgets it and rebuilds each cell with its default. A cell drawn with fallback settings keeps its *auto* mark instead.
- **Settings → saved items** lists the remembered renders as *Remembered renders*, and the options' height, level and whether they are shown under *Layout*, so either can be cleared there.
- **The note on what Apply would do ("matches c262", "1 of 2 differ") is shown, in the foot, beside the cost chip.** It was built in 2.x and never shown (the audit's finding).
- **A help too tall for its window drops its movie before it scrolls.** A help that scrolls takes the pointer, and in a small window it covered the controls under it: in a 477 px window the Voxel help with its movie covered More and Apply. The window opens at least 760 px tall where the screen has room.
- Measured on the way: when a window's document shuts down, Chrome takes the event listeners off every node still in it. Options brought back after their window had closed answered no input, so they now leave the window on its `pagehide`, before it closes.
- The hover help moved from `app.js` to `static/js/helphover.js`, one hover per window. The panel's decisions (levels, the title, the annotation note, a render of a cell's own, the remembered renders, the pickers' groups) are `static/js/renderpanel.js`, pure, tested by `tests/js/test_renderpanel.mjs` (12 cases). `tests/unit/test_render_schema.py` checks that every panel control has one step and one level, that Simple shows something for every technique, and that every preset is in one family.
- **Browser checks.** New: `tools/check_renderdock.py`, 29 of 29: the dock, the levels, the splitter, More, and the window through its own DevTools page (headless Chrome gives every window 800 × 477 px, so the check sizes it 400 × 820). Updated for the docked panel and its levels, then run against this tree: `check_curve_averaging.py` 24 of 24, `check_curve_links.py` 42 of 42, `check_renderer.py` 224 of 224, and `check_app.py`'s voxel, race, fine, conflicts, helpmovie, narrow, undo, graphapp, download, notice and draws sections, 116 of 116. `check_dropdowns.py` 153 passed, 5 failed and 2 skipped, then its screenshot section alone 10 of 10 once its clip was put back on the panel (widened, it took in the 3D view). The 4 left fail the same on 2.55.0's code, run with this change set aside: search-label-filter, graph-marker and graph-colormap are not reachable by a click, a press on another select, and Render compare's Difference header. Its More-menu section is skipped now that the menu holds no select.
- Nothing about geometry changes: no surface is built differently and `GEOMETRY_VERSION` is unchanged. Render compare's panes keep their row and More menu.

## 2.55.0 — 2026-12-11

### Screened Poisson: one surface fitted to the annotations

- **A new technique, *Screened Poisson*, builds the surface from points on the annotations themselves, with the method Becca Pfeiffer sent (Kazhdan and Hoppe, *Screened Poisson Surface Reconstruction*, ACM TOG 32(3), 2013).** On RPC1 c262, a cell traced in outlines with processes 0.1 to 0.5 µm across, Closed curve at the 0.25 µm the app seeds it with lost most of the arbor: its fixed box filter erases anything under about 1.5 voxels in radius, and the surface came out in 84 pieces, 0.201 µm from the annotations on average. Screened Poisson draws it in 6 pieces (one main body) at 0.026 µm, in 23 s on 4 threads; Hybrid is 0.139 µm in 106 pieces, Voxel remesh 0.260 µm, and Voxel remesh + MeshLab Poisson 0.260 µm too, since MeshLab is given the finished surface. Inferior c1178 (2,254 discs, 180 outlines): one body at 0.071 µm, where Voxel remesh is 0.593 and Closed curve 0.25 is 0.097 in 42 pieces, 20 s. Inferior c943 (discs only): 0.119 µm in 2.5 s.
- **What it reads.** Every traced outline as its outline and every disc as its circle, with each link drawn through the sections it crosses, as Closed curve reads them. Each section's outlines are united before they are sampled; without this a disc's circle inside its link's run put points inside the cell, and c1178 came out in 397 pieces. Each point's normal leans by the slope of the surface between neighboring sections. Where a section has nothing above or below, a lid is added. Crumbs of a few triangles beside a larger piece are taken out. Smooth discs ×r, Smooth outlines µm, Curve links µm, Bridge skips µm, Follow links µm, Tube depth µm and Smooth surface µm apply as under Closed curve; Pathway, Passes, Decimate, Voxel size and Join bodies do not.
- **Three settings, the same for disc, traced and mixed cells.**
  - **Detail µm** (0, automatic): the finest feature kept, the octree's cell. Automatic is half the radius of the thinnest annotations (2nd percentile), at most 0.1 µm, coarsened to stay within three times the Face cap in raw triangles. On c262 that is 0.042 µm. The solver's box is sized so that a cell is exactly the detail asked for; before, 0.15 and 0.1 µm built the same octree.
  - **Fit α** (4, the paper's value): how strongly the surface is held to the points; 0 is the unscreened method of 2006. On c262 without a Face cap: 0.032 µm at α 0, 0.025 at 1, 0.023 at 4, 0.022 at 8. Edges sharpen as α rises (0.37, 0.66, 1.22, 1.49), because the outlines step from section to section.
  - **Face cap** (1,000,000): the surface is decimated to it. On c262: no cap 2.4 M triangles at 0.023 µm, 1 M at 0.026, 400 k at 0.037 in 11 s.
- **It needs MeshLab on the server.** The solver is MeshLab's (pymeshlab, GPL-3), run in a child process as the MeshLab remesh is; the preset is greyed out where the server lacks it. The solver's threads are set by `SBFSEM_POISSON_THREADS` (default 4, or the number of cores if fewer): on c262, 43 s on one thread, 30 s on two and 20 s on four. Threads finish in any order, so the output is sorted into one order before it is kept. On production c262 takes 72 s and c943 5.4 s; the cost chip estimates the time from the number of annotations (0.022 s each, set from those two). The build gate prices c262 at 2,900 MB, and the service rose by about 1,500 MB building it.
- **Nothing else changes.** The library's and the API's defaults are MATLAB's, as before. The app's default (Voxel remesh) and the technique each cell starts on are unchanged. Switching traced cells to Screened Poisson is an app default, left to the user. The new options are kept out of every other technique's cache key, so no surface already built is rebuilt (`GEOMETRY_VERSION` unchanged).
- Hover help: the Method movie shows Screened Poisson, and Detail µm, Fit α and Face cap have movies of their own on c1178.
- API: `method=poisson` (alias `screened`) with `poisson_um` (0 to 1), `poisson_weight` (0 to 32) and `poisson_faces` (0 to 5,000,000) on the mesh, export, difference and render-preference routes.
- Tests: `tests/unit/test_poisson.py` (new, 18): ring normals both ways, cut-outs, united outlines, a widening cone's lean, lids, the detail plan and the box, crumbs, a stack of circles as a cylinder within 8 % of its volume, a c943 build with its own cache entry and the gate's price. The render-schema, estimate, geometry-version and node tests are re-pinned for the three new options and the fourteenth preset.

### Closed curve picked from the Method list is named Closed curve

- **Choosing Closed curve from the Method list, rather than from the technique picker, left the picker on *Custom…*.** The picker compared the pathway too, and the app's pathway is Voxel remesh, which Closed curve does not use. A technique with no pathway (Closed curve, Screened Poisson) now matches its preset whatever the pathway.

## 2.54.1 — 2026-12-11

### Open in Viking says "Viking did not open", and why

- **When a launch from Open in Viking is answered by nothing, the launch tab now says *Viking did not open.* instead of *Viking client is not installed.*, and names both causes.** Viking writes its link handler (`HKCU\Software\Classes\viking`) the first time a person starts it, not when it is installed, so on a computer where that person has never run Viking the link goes unanswered too, and "not installed" was the wrong diagnosis (found with [Viking] on 2026-09-26 and left unfixed until an audit of open items on 2026-12-11). The notice now suggests starting Viking once from the Start menu and trying again, or installing it; the installer's address, the Viking Test button and the six-second wait are unchanged. 2 of 2 launch-page tests fail on the old page.

### Notes brought up to date

- The bug rules (`.claude/rules/common-bugs.md`) said OData's `Created`/`LastModified` are labeled Pacific. Viking relabeled them `Z` on 2026-10-15, and the code has read them with `odata_utc` since 2.4.0; the rule now says so.
- Comments in `sbfsem.io.corrections` and `sbfsem.analysis.correction_checks` still expected [Viking-Server] to add a curve-fit extent ratio to `CorrectStructuresRequest` (field 6). That rule was reverted before release (2026-10-23) and Viking removed the curve fit in service 1.5.0; the comments are gone, and the correction log's 4x is described as its own test, never sent to Viking. No behavior changes.

## 2.54.0 — 2026-12-11

### Synapse distance: your own groups, pasted from a spreadsheet, and your own colors

- **Group by → My groups (pasted)** takes groups a person names, pasted straight from a spreadsheet (asked for in the lab on 2026-12-11: Viking's partner labels are not a paper's groups, "SAC" and "SAC (SSP)" being two labels, and amacrine labels carrying their tracer's initials). The box reads one row per ID (the group's name, then an ID; a header row skipped; rows of one name merged; `SAC: 1, 2` typed by hand) or one column per group (the name on top, the IDs below), says what it read before **Apply**, and names the line of anything it cannot read. Each ID is a Structure ID in the cell's volume: a synapse of the cell (the table's `SynapseID`) puts in that synapse, a partner cell every synapse of the cell linked to it. Both share one numbering, so neither is taken for the other; on c21768 and c19235 no Location ID equals a synapse or partner ID either. The card says how many IDs matched as synapses and as partners, lists those found on neither without stopping, and counts the synapses in two or more groups (a dot in each) and those in none (left out of the plot unless **Show synapses in no group** adds them as a gray box). Boxes come in the order pasted; an empty group is listed with n = 0. The paste is kept in the browser per cell (the last 50), never on the server.
- **A color for every group, under every grouping.** Each row of the table has a swatch (the color picker) and a hex box; a `#rrggbb` cell in the paste sets a group's color too. The box plot, the view from above and the files use them. Colors are kept in the browser per volume and group name, so a group keeps its color on every cell and under every grouping that has it; **Default colors** forgets those shown. Partner labels and pasted groups now take a palette of 18 colors in order (labels were all gray before), passing over any color within 80 RGB steps of one chosen for another group, so a default never looks like a chosen one. Synapse types and partner classes keep their colors until one is chosen.
- **With your groups the view from above colors each synapse by its group**: one in two groups is filled in the first one's color and ringed in the second's, one in none small and gray; the legend counts every member of each group. Its title now wraps, as the positions note ran past the figure.
- **Files.** With groups, every row of the .csv and .xlsx has a `Groups` column; the .xlsx adds a **Groups** sheet (each group's IDs given, matched as synapses and as partners, not found, synapses counted and those before the point) and a **Colors** sheet (each group's hex code and a filled cell). The About sheet's summary line names the grouping in words. `SmoothedPathDistance_um` is now rounded in the files like the other distances (it was written unrounded).
- **API**: `POST /api/neurons/{source}/{id}/synapse-distances` and `.../synapse-distances.{fmt}` take the GET's parameters as a JSON body plus `groups`, `colors` and `show_ungrouped`; the card uses them, as a paste is too long for a link. The GET routes and their answers are unchanged. Each summary group carries its `color`. **Library**: `synapse_distances(..., groups=)`, `assign_groups`, `group_check`, `group_colors`, and `groups=`, `colors=`, `show_ungrouped=` on `distance_summary`, `distance_plot`, `topdown_plot` and `distances_to_xlsx`; without them the output is what it was (MATLAB's defaults).
- Checked on Inferior c21768 and c19235 with groups made of each cell's partners labeled SAC, wf AC, parasol and smooth, three synapses by their own ID and one ID that is no one: every group's n and median matched a count made separately in pandas (c21768 SAC 11 synapses, wf AC 52, parasol 31; 21 in two or more groups, 23 in none; c19235 9, 22, 11; 5 and 35), and the stray ID was listed as not found. In the browser: a pasted column layout with a color row, Apply, a typed hex color, the .xlsx downloaded by POST with the groups and colors.
- Tests: `tests/unit/test_synapse_distance.py` (+3: named groups by synapse and partner IDs, the default and chosen colors, the figures and files with groups), `tests/unit/test_web.py` (+1: the POST report and downloads, and the refusals), `tests/js/test_synapsedistance.mjs` (+8: the two paste layouts, the header, the colors, IDs as Excel writes them, the problems named by line, the browser's stores, the request body, the matching lines).

## 2.53.1 — 2026-12-10

### Synapse distance opens on the smoothed path

- **The Analyses tab's Synapse distance card now opens on "Along the skeleton, smoothed"** (the user's choice). The raw path is still one click away under Measure, and every row of the .csv and .xlsx still carries all four distances. The library and the API keep MATLAB's raw path as their default. Measured on Inferior c21768 and c19235 with the web app's settings: a straight line from the soma to the first branch point, which no path can undercut, is 42.2 and 47.4 µm. The smoothed path is 47.5 and 50.8 µm (1.13 and 1.07 times the straight line). The raw path is 58.3 and 63.0 µm with Viking's section correction (1.38 and 1.33 times) and 98.3 and 83.2 µm without it. Along the axon each section steps 0.09 µm in Z while the annotation centers move a median 0.07 µm sideways, even with the correction: wobble the raw path counts as length. Averaged over more annotations, the two settings' tracings agree from about 12 annotations either side, at 47 to 48 µm on c21768, where the smoothed path already sits. From the first branch point the raw path is longer by 4.5 µm at the median on c21768 (7 %) and 1.3 µm on c19235 (4 %); from the soma, by 12 to 13 µm (11 %).
- **Corrected: the smoothed soma-to-branch lengths quoted for 2.53.0.** The entry, the user guide and `smoothed_graph`'s docstring gave 52.2 and 50.3 µm for c21768 (52.5 and 51.9 for c19235). Those numbers came from the smoothing before each run's length was scaled. The released code gives 47.8 and 47.5 (51.7 and 50.8), and all four places now say so. The per-synapse figures (0.28 and 0.23 µm between the two settings, against 7.19 and 4.27 raw) were right, and so were every table and figure the code made.
- Tests: `tests/js/test_synapsedistance.mjs` (+1: the card's first settings ask for the smoothed path; the API's default stays `path`, already held by `test_web.py`).

## 2.53.0 — 2026-12-10

### Synapse distance: from the soma, the first branch point or any annotation

- **A Synapse distance card on the Analyses tab measures how far each synapse of a cell is from a point on it, and groups the distances by synapse type and by partner** (asked for in the lab on 2026-12-10 for Inferior Monkey c21768 and c19235: the distance from the central axon after it branches, by the partner's type, as Patterson et al. 2022, *Curr Biol* 32, Fig. 2C and 3B–C did from the soma). The point is the **soma** (the largest annotation, MATLAB's rule), the **first branch point** (found from the soma along the arbor that holds the most synapses: the first annotation outside the soma with two branches that each lead to at least 5 µm of cable, a knob), or **any annotation of the cell** by Location ID, typed or taken from the 3D view's choice with **Use chosen**. The card shows a box plot with every synapse a dot (the paper's style: box at the quartiles, whiskers to the extremes), a view from +Z with the skeleton as wide as its annotations, the synapses in their 3D-view colors, the points in red and a scale bar, and a table of the groups. Downloads: the table as .csv and .xlsx (one row per synapse, partner and point; the .xlsx adds a summary per point and an About sheet defining every column) and both figures as .png, .pdf and .svg, named with the cell and its volume.
- **Four distances, every one in every row:** along the skeleton (MATLAB's `getSynapseSomaPathLength` when from the soma), along the skeleton smoothed (new), radial in the section plane (the paper's measure) and straight in 3-D (MATLAB's `getSynapseSomaDistance`). **Only synapses past the point** keeps those farther from the soma on the point's side, "after axon branching"; the table keeps every synapse with a `Downstream` column. Grouping by partner counts a synapse once per partner linked in Viking (a ribbon dyad is in both partners' groups), asked of Viking each time; a partner's class (GC, AC, BC, HC, PR) is read from its label's words.
- **Why a smoothed path.** Section-to-section wander in X and Y adds to every path measured link by link. On c21768 the axon from the soma to the first branch point is 98.3 µm along the skeleton without the section correction and 58.3 µm with it (c19235: 83.2 and 63.0); with X and Y averaged over 5 annotations either side along unbranched runs (branch points, tips and Z kept, each run's length scaled so a straight run keeps its own), 47.8 and 47.5 µm (51.7 and 50.8; corrected in 2.53.1). A synapse's distance from the branch point changes between the two settings by 7.19 µm at the median (12.84 at most) along the raw skeleton on c21768 and 4.27 (8.58) on c19235; smoothed, 0.28 (1.17) and 0.23 (1.99); radially, 0.22 at most. The user guide recommends the smoothed path or the radial distance for a figure.
- **On the two cells** (giant bipolar cells; web app settings, Viking's section correction, synapses placed on the nearest link): c21768's first branch point is Location 899128 on section 912, 58.3 µm from the soma, with branches of 174.7 µm (72 synapses) and 103.3 µm (36). From it, median smoothed path: ribbon outputs 66.2 µm (n = 65), conventional inputs 33.0 (33), unknown 35.2 (10). c19235's is Location 540981 on section 649, 63.0 µm from the soma (branches 234.2 µm with 75 synapses and 14.1 µm with 3): ribbon outputs 38.8 (41), conventional inputs 22.0 (25), unknown 18.5 (12). Six synapses checked by hand against independent code (brute-force link search, unweighted path, summed steps) agree to 0.001 µm. Where thick branches part from thin ones is left to a person's pick: in these terminals the radii run from 0.2 to 0.8 µm with no clear step.
- **c19235 has a piece of three annotations not linked to the rest** (sections 631 to 633, Locations 540857, 540859 and 647340). Ribbon 19282 (Location 540858) sits beside it; under MATLAB's placement (nearest annotation center) it lands on the piece and has no path, while the card's placement puts it on the main skeleton 0.79 µm away (80.3 µm from the soma). The count line says how many synapses have no path.
- **Library and API.** New `sbfsem.analysis.synapse_distance`: `synapse_distances` (a DataFrame, one row per synapse, partner and point), `first_branch_point`, `smoothed_graph`, `partner_class`, `distance_summary`, `distance_plot`, `topdown_plot`, `distances_to_csv`, `distances_to_xlsx`. Its defaults are MATLAB's: from the soma, each synapse at its nearest annotation center (`placement="annotation"`), the soma path of a tree equal to `synapse_soma_path_length`'s (7e-14 µm on c19235; 0.09 µm on c21768, whose six loops MATLAB's hop-count path takes differently); `placement="segment"` is the card's. The MATLAB ports in `sbfsem.analysis.synapse` are unchanged. `SbfsemService.synapse_distance_table`, `synapse_distance_report` and `synapse_distance_file`; `GET /api/neurons/{source}/{id}/synapse-distances` and `.../synapse-distances.{csv,xlsx,box.png,box.pdf,box.svg,topdown.png,topdown.pdf,topdown.svg}`.
- Tests: `tests/unit/test_synapse_distance.py` (new, 30, on a cell built by hand: the branch point past a spur, distances worked out by hand, MATLAB parity, a row per partner, partner classes, an unlinked piece, smoothing that shortens a zigzag and leaves a straight run, summaries, figures and files), `test_web.py` (+2: the answer, a cell with no branch point, every download), `tests/js/test_synapsedistance.mjs` (new, 7: the card's decisions).

## 2.52.0 — 2026-12-10

### Find's results as a table of ID, label and type, with a .csv

- **Search by label now lists its matches as a table of ID, label and type, and saves them as a .csv** (asked in #ai-requests on 2026-12-10, "ON BP" in Temporal Monkey). The reader took the 582 matches for cells mixed with postsynapses. Measured that day on Temporal Monkey's OData, 578 of the 583 are cells and 5 are child structures (3 postsynapses, 2 conventional synapses). What lengthens the list is the 36 labels that contain the term ("ON BP" 483, 479 of them cells, "ON BP S4/5" 15, "ON BP S5" 15, "ON BP S4" 8, "S-ON BP" 4, " ON BP" with a leading space 4, ...). So the table has a **Label** menu instead of a cells-only switch: "All 34 labels (583)" (labels are compared trimmed, so " ON BP" is "ON BP"), then each label with its count, most common first. The count, **Add all** and the .csv follow it. A heading click sorts by that column (ID ascending to start; again reverses). The header stays in view and the table is 280 px tall instead of the list's 160. A tick-all box ticks the rows shown.
- **A child structure's row names the cell it belongs to and loads it** (the user's choice): "Postsynapse in 3134" in amber, and a click, Add selected or Add all loads c3134, each cell once (583 rows, 582 cells to add). Before, a click loaded the synapse's own ID as if it were a cell.
- **Download .csv** saves the rows shown: `Volume, StructureID, Label, Type, TypeID, ParentID`, every ID with its volume (ground rule 11), named `<volume>-label-<term>[-<label>].csv`. A label a spreadsheet would read as a formula (`=`, `+`, `-`, `@` first) is written after a `'`.
- **The search's match ignores case**, as Viking's `contains` does ("ON BP", "on bp" and "On Bp" all find 583). The user guide and the API docs now say so.
- **Library and API.** `ODataClient.ids_by_label` also selects `TypeID` and `ParentID`: the same rows, with the MATLAB's two columns first. The search's disk copy, used only when Viking cannot answer, is keyed anew once. New `ODataClient.structure_type_names` reads the volume's `StructureTypes` (50 rows, 0.3 s; Viking pads each name with spaces to the column's width, stripped here), `live` in `QUERY_POLICIES`. `GET /api/volumes/{source}/search` answers in ID order and fills `type_id` (null until now: the query never selected it), plus new `type_name` and `parent_id`. When Viking cannot name the types, the library's names for the IDs stand in, so the matches are never lost for want of a column.
- Layout: no sideways scroll in the cell list at 220 px (a window under 720 px; the table drops to 11 px there), 300 px and 520 px, nor in the full-width list on a phone (375 px), in both themes. At 300 px Add selected and Add all share a row and Download .csv takes the next.
- Tests: `tests/js/test_searchtable.mjs` (new, 10: the label menu and its counts, the filter, the Type cell, the sorts, the cells a child loads, CSV quoting and the formula guard, the file and its name), `test_service.py` (+2: type names, parents and ID order; the names when StructureTypes is not answered), `test_odata_audit.py` (the label search's select now asks for TypeID and ParentID; StructureTypes' names are stripped), `test_odata_policies.py` (`structure_type_names`).

## 2.51.0 — 2026-12-08

### Each volume's Organization as Viking's Identity Server names it

- **The Volumes card's *Organization* is now the name of the organizational unit of Viking's volume tree that holds the volume, where this server has read a tree that lists it.** James Anderson confirmed on 2026-12-08 (#ai-requests, the per-volume defaults thread) that the organization he meant is "the name of the organizational unit in the volume tree". Read anonymously that day (the tree is `[AllowAnonymous]`), RC1 and RPC1 sit in *Jones Lab*, where this server's volume table types *Marc*. The Neitz volumes, RC2 and RPC2 are listed only to a signed-in user, so their names arrive with the first Viking sign-in that can open them. Hover says where the name came from, and what the volume table says where the two differ. A volume no tree has listed shows the volume table's name, and its hover says so.
- **Read without slowing anyone down.** A signed-in user's own tree is read after a permissions refresh, only when one of their volumes has no name here or one an hour old, and at most once an hour per session (0.12 to 0.23 s, 3.3 kB). The anonymous tree is read in the background at most once an hour (every 10 minutes after a failure) and names the public volumes on a server nobody has signed in to with Viking. A tree that cannot be read never fails a sign-in; the names stay as they were. Names are kept for everyone in `$SBFSEM_AUTH_DIR/viking-organizations.json` (the user's choice: a name describes the volume, not the person whose tree gave it), so they survive a restart, and they are shown to anyone this server lists the volume for. A unit that holds a volume's context itself names it, not one above; a context is matched to our volume by the permission list's rule, OData root included, so a test database that shares a name names nothing. The service log names each organization when it is first read or changes. `SBFSEM_VIKING_ORGANIZATIONS=0` turns the reads off.
- **`lab` is unchanged, and so is what it does.** `GET /api/volumes` adds `organization` and `organization_from` (`viking` or `table`) beside it. The Neitz volumes' default section correction stays keyed by the typed `lab` (the user's choice), so a unit renamed or moved in Viking cannot change a volume's correction. The parameter list (`/api/volumes/parameters`) gains `organization` (*Organization*, from Viking), and `lab` is now labeled *Organization (volume table)*: 26 parameters. The library's volume table and its defaults are untouched (ground rule 1).
- Tests: `tests/unit/test_viking.py` (+12: the tree's units, innermost unit, a test database at another OData root, a volume in two units, the anonymous call without a token, the store across a restart and an unreadable file, sign-in reads and their limits, a failing tree, the reads off, the anonymous read and its retry, and `/api/volumes` for a signed-in user), one in `test_web.py` (without Viking the organization is the volume table's), one in `tests/js/test_settings.mjs` (the card's cell and hover). The suite turns the reads off (`tests/conftest.py`), so no test reaches the identity server.

## 2.50.1 — 2026-12-08

### Organization and MATLAB short name, as James Anderson asked

- **The Volumes card's *Lab* column is now *Organization*, and the parameter list's *Abbreviation* is now *MATLAB short name*.** James Anderson asked for both in the per-volume defaults thread, after reading 2.50.0's parameter list: Viking's Identity Server calls the owner of a resource its organization, and he did not know what Abbreviation meant here. It is the one-letter source name MATLAB's SBFSEM-tools accepted (`i`, `n`, `t`, `c`, `r`, `d`), which this library still takes. A volume's hover in the card now says “`i` is its MATLAB short name”.
- **Only the labels changed; the keys did not.** `lab` and `abbrev` stay in `/api/volumes`, the settings payload and `/api/volumes/parameters`, so nothing that reads them breaks, and the value is still the one typed in this server's volume table (Neitz, Marc), which sets the Neitz volumes' default section correction. Reading the organization from the Identity Server's volume tree instead waits on James Anderson's answer about its unit names. Tests: `tests/js/test_settings.mjs` (the column and the hover).

## 2.50.0 — 2026-12-08

### A Reviewer may change a volume's defaults for everyone, and the volume parameters are listed for Viking

- **Settings → Volumes stays open to everyone, and a person ranked Review on a volume in Viking may now change its defaults for everyone.** James Kuchenbecker asked for this on 2026-11-18, in James Anderson's per-volume defaults thread. A site admin (`SBFSEM_ADMIN_USERS`) may do the same. Production's 42 stored Viking sessions hold only `Read`, `Annotate` and `Review` per volume: 211 grants of all three, 20 of Read and Annotate, 98 of Read alone. No `Admin` has been seen, but one would count. *Change defaults* turns four columns into controls: *Transforms* (whether a load draws cells through the volume's current section transforms, where they are read here), *Correction* (Residual field or None), *Flip Z*, and a new *Note* column. Each change is kept on the server at once. A changed value is shown in the accent color, and its hover says who set it, when, and what is built in. ↺ puts the built-in value back. *Changes to the volumes' defaults* under the card lists every change with who made it. The Volume menu's hover shows a volume's note. Flip Z changes only for browsers that have not set it by hand on the volume. The page that made the change shows the new Flip Z at once.
- **What may be changed is defaults only (the user's choice).** The scale, section thickness, section count, markers and cones stay read-only: they come from Viking or the data. None of the four changes the surface built from a given setting, because a cell's correction and registration are already in its copy tag and the mesh key. So there is no `GEOMETRY_VERSION` bump. The library's volume table and its MATLAB-faithful defaults are unchanged (ground rule 1): only the web service reads the changes.
- **Kept and logged on the server, in a new directory** (`/srv/sbfsem/volume-settings`, `SBFSEM_VOLUME_SETTINGS_DIR`), made with the three edits of ground rule 10: the unit's `Environment=` and `ReadWritePaths=`, and `bootstrap.sh`. `overrides.json` holds only what differs from the built-in value, with who set it and when; it is replaced whole and written under a lock. `audit.jsonl` holds one line per change, appended before the change takes effect: UTC time, user, Viking user id, the right that allowed it, volume and Viking name, setting, old and new values, and the built-in one. A new deploy test checks that every directory the unit names is writable and made by `bootstrap.sh`.
- **The parameter list, for Viking's developers to choose from:** `GET /api/volumes/parameters` (JSON, or `?format=csv`), open without a sign-in like `/api/build`. It lists all 25 parameters a volume has here (key, label, type, unit, meaning, source, where in the API it is read), each `editable` (4), `read-only` (18) or `candidate` (3: Light background, scale bar length and the INL/GCL sheets, which each browser keeps today and which could become per-volume defaults). It names no volume's values and no person. The card links it (*Every parameter: JSON · CSV*).
- API: `GET /api/volumes/settings` and `PUT /api/volumes/{source}/settings` (JSON only, as the admin routes); `/api/volumes` adds `note`, and its defaults are the values in force. Tests: `tests/unit/test_volume_settings.py` (new, 15: the store, the defaults a load gets, who may change what under Viking, built-in and no sign-in, the open list), three cases in `tests/js/test_settings.mjs`, one in `test_deploy_files.py`. Checked in the browser on a dev server, in both themes at 1,500 px: a note set and put back, an Inferior Monkey Flip Z default flipped the open view and ↺ put it back, the history listed all four changes, and there were no console errors.

## 2.49.0 — 2026-11-24

### Tube depth µm: how deep a tube between two discs may be, in Voxel remesh and Closed curve

- **Hybrid ballooned a fat process that crosses the sections at a slant, and Closed curve flattened the processes that climb at a shallow angle** (the user's report, Inferior c1178). A disc says how wide a process is, never how deep, and the two methods read the depth two ways.
  - **Voxel remesh draws every tube round, as deep as it is wide.** c1178's left process (discs 1.2 to 1.7 µm in radius on sections 1185 to 1252, running 8 µm sideways over 6 µm) rose a full radius above and below its stacked discs. Its discs are built in a fat-cluster field, where Exact tubes never reached, and they run 45 to 70° from vertical, past that knob's 60° anyway. That is why setting it to 33° or 50° changed nothing there.
  - **Closed curve draws each link between two discs on its own two sections only.** A process climbing at a shallow angle is a ribbon two sections tall. In c1178, 2,233 of 2,248 disc links go to the next section and 60 % climb under 30°.
- **New render option, Tube depth µm** (0 to 5; 0, the default, changes nothing in any method). It sets how far a tube between two linked discs may reach above and below its own axis. Above 0 both methods draw the same tube: as wide as its discs, at most this deep, never thinner than the discs. A process no wider than twice the depth stays round; a wider one keeps near its stacked discs. Under Voxel remesh and Ultraliser (Cylinder, Tube and Hybrid's discs), a round cone wider than the cap is squashed along Z, in thin chains and fat-cluster runs alike. Under Closed curve each disc link is also drawn as that tube, on every section it reaches. No annotation moves.
- Measured on c1178 at Voxel 0.25 µm: the depth of the surface through the middle of each disc link, per width of its discs (a round tube is about 1).
  - Thin links climbing under 20° (150 sampled): Closed curve 0.44 → 0.89 at 0.6 µm; Hybrid 1.01 → 1.00.
  - The left process (67 links): Hybrid 1.21 → 1.00; Closed curve 0.87 → 0.98.
  - `sbfsem-measure`, 0 → 0.6 µm. c1178 Closed curve: 42 → 32 separate bodies, creases per µm² 1.19 → 0.57, build 1.7 → 3.6 s, peak 304 → 409 MB. c1178 Hybrid: mean distance from the annotations 0.157 → 0.135 µm, one body, peak 677 → 584 MB. Inferior c16137, traced with discs alone: Closed curve 98 → 50 bodies, creases 1.95 → 1.18; Hybrid unchanged (its discs are all thinner than the cap). The distance is measured to each disc in its own section plane, so it scores any depth as surface no annotation drew: Closed curve's rises 0.097 → 0.140 µm on c1178. It cannot say which depth is right.
- **What it cannot know.** Annotators draw a disc at a process's width, and a round process crossing the sections at a slant is longer in each section than it is wide. Beside the left process its traced outlines (1179 to 1184) measure 6.7 × 4.3 µm: the shape a round process 4.3 µm wide makes crossing at about 40°. A depth under a process's radius draws it flatter than that; there the round tube is the closer of the two. That is why it is off by default.
- **Tried and turned down:** Exact tubes extended to 90° and into the fat-cluster fields. The left process runs a median 62° from vertical and the thin processes 69°, so no angle hugs the one and keeps the other round. At 89° a quarter of the thin links came out 0.70 of their width or flatter, with hairline creases (`docs/context/rejected-ideas.md`).
- At 0 every surface keeps its cache key and mesh id, and c1178's Closed curve and Hybrid surfaces are the same, byte for byte. The render estimate prices a Closed curve raster without the tubes' slices; the build gate counts them. Hover help: a movie under Hybrid (the left process) and one under Closed curve (thin processes from the side). Tests: `tests/unit/test_tube_depth.py` (new, 9), and the schema, key and form tests that count the options.

## 2.48.0 — 2026-11-20

### Edits made in Viking reach the app, and a refresh brings them

- **Linked neurons showed partners Viking had labeled as unlabeled, and synapses it had linked as "unlinked", through reloads and its own ↻ Viking.** Inferior c51578, sorted by synapse type, showed c211534, c211539, c211570 and c211627 with no label, and synapses 211401, 211648, 211698, 211700 and 211797 unlinked.
  - **Cause.** Production's disk cache held the link answer for those synapses from 2026-11-19 21:30 UTC: 39 links where Viking has 44. The five links were made between 22:02 and 22:29, and the labels after that answer too. The StructureLink and label queries kept their first answer for good, and ↻ Viking rebuilt the table from the same answers.
  - **Fix.** The links and labels are now asked of Viking for every view of the table, the downloads, the Network tab and GraphApp's "link cN". All the cell's synapse types go in one batched query, the batches side by side: about 0.3 s for c51578 from the server, where a query per type took 2.1 s. On the dev server c51578 now reads 205 linked to 117 partners with 3 unlinked, Viking's own numbers; production had 197, 115 and 11.
  - **The card now says what it shows.** Its count line's tooltip names when Viking was asked. A red line says when Viking could not be reached and the table is its last answer, with the time. Another says when Viking has changed the cell since it was loaded. **↻ Viking** now loads the cell again from Viking, as the row's ↻ does, then asks for the table.
- **An audit of every path from Viking to the screen** found the same fault elsewhere: `docs/context/viking-freshness-audit-2026-11-20.md`.
  - Every Viking query now has a declared policy (`QUERY_POLICIES`). **live**: asked every time; the stored answer only when Viking cannot answer, and then the caller is told. **checked**: a cell's own rows, kept and checked against Viking. A query without one fails `tests/unit/test_odata_policies.py`.
  - Label search, structure specs, Graffinity's wildcard starts and the structure lists were kept for an hour. They are live now: a volume's whole label list is 85 KB, 0.13 s.
  - The Goto Location lookup was kept for good. It is live now.
  - **Graffinity** kept one graph per volume from query to query, from answers kept for good. Its "Re-fetch links from Viking" box re-read the same answers. Every query now builds its own graph from live answers, and the box is gone.
  - **The check of a loaded cell could not see a link made or removed between two annotations that already exist**: it moves neither the newest edit nor the count. In c51578, 369 of 571 links are newer than both their annotations. The surface on the server's disk was keyed without the links too, so the refresh the user guide prescribes for a slit served the old surface. A cell's LocationLinks signature is now asked (their count and the newest link, one request of 0.12 s), compared on every load and freshness check, and part of the surface's disk key.
  - **A cell's synapses were compared by count only, and not on load.** A retagged or moved synapse never read as a change. They are now compared by date too: the child structure rows are fetched, and Viking's depth-1 stamp matches to the SQL tick on c51578, c211402, c943, Temporal c108 and c16137. A load now refetches a cell whose links or synapses changed, not only its annotations, and trusts a check for 5 s instead of 30.
  - **The bulk SWC archive** put a cell that was not open in the page in as first fetched, for good. Each cell is now checked against Viking as a load is.
  - **Vessels** were drawn from their first answer for good. The vessel mesh is now keyed on each vessel's state in Viking, and a changed vessel is read again.
  - **The page** keyed the Morphology card, the Analyses, Annotations and Stratification redraws, the Skeleton check and GraphApp's synapse points on the newest annotation's stamp. An Update that fetched new synapses or links left them as they were. They are now keyed on the summary's new `viking_token`, and the browser's surfaces on `surface_token`, which carries the count and the links. GraphApp's partners are asked again after 20 s.
  - Every `/api/` answer is now `Cache-Control: no-cache`, so no browser or proxy may reuse one without asking. None was reused before, but only because nothing said it could be. `no-store` was tried first: under it Chrome reported the finished surface download as aborted (the browser check's `download` section failed 3 of 4 runs; 3 of 3 pass with `no-cache`).
- **A connection Viking drops is asked again once, on a new connection.** Right after the first deploy, both StructureLinks requests of c51578's report failed with `SSL: UNEXPECTED_EOF_WHILE_READING`: they were sent on keep-alive connections Viking had closed while idle. The report fell back on the stored answer and said so. Such failures had gone unseen while these answers came from the disk. Every query only reads, so asking again changes nothing; a timeout is not asked again. After the second deploy, two reports a minute apart answered live in 0.6 to 0.7 s.
- **Cost to production.** The surface disk key names the links, so every surface on the server's disk is built again the first time it is viewed. The keys before it are not read, because nothing in them says which links a surface came from. Each cell's first load also refetches its links and children once.
- **Left for the user to decide**, as listed in the audit: the IPL boundaries are files shipped with the package and never follow Viking; the library's `load_neuron` keeps a cell's rows on disk unless asked inside `fresh()`; a tab left open hears of a later edit only on a reload.
- Tests: `test_odata_policies.py` (new, 46), plus new and changed tests in `test_freshness.py`, `test_analysis_audit.py` (c51578's case end to end through the client), `test_odata_audit.py`, `test_service.py`, `test_web.py`, `test_io.py`, `tests/js/test_state.mjs` and `tests/js/test_appcore.mjs`. Ten recorded test answers moved to the new link and child query URLs, unchanged.

## 2.47.0 — 2026-11-17

### Flip Z is kept per volume, and RC2 starts with it on

- **RC2 now opens with Flip Z on, and each volume keeps its own Flip Z.** James Anderson asked for this on 2026-10-30: "the RC2 volume should have Invert Z enabled by default unless the user has saved that setting differently". The IPL boundary markers explain why. In the three Neitz monkey volumes the GCL lies below the INL (median Z: Inferior 52.0 against 70.5 µm, Nasal 63.0 against 93.0, Temporal 25.5 against 48.0). In RC1 and RC2 it lies above (RC1 22.3 against 7.2, RC2 88.2 against 44.5). So unflipped, the rabbit volumes draw the retina the other way up from the monkeys. RC1 measures the same way, but only RC2 was asked for, so RC1 stays off.
- **What you set stays with the volume.** Once you set Flip Z by hand on a volume, this browser keeps that setting for it, in every tab, and a volume you have not set starts from its own default. The Volume menu decides which volume's setting applies, because the scene has one Flip Z whatever volumes its cells come from. Undo puts the volume's setting back along with the box. Until now, Flip Z was one setting per tab that followed you from volume to volume.
- **A session or workspace saved before 2.47.0** comes back with the volume's own default, because Flip Z off was then the default and not a choice. A Flip Z this browser had on is kept as the choice for the volume it was saved on; a workspace someone sent does not set one. When that turns Flip Z on, the saved view moves with it, as a click on the box moves it, so the cell is drawn upside down where it was. Without this, an older RC2 session came back looking at where its cells had been (checked in the browser on RC2 c5106: the view's target went from z 52.6 to −52.6, and the cell stayed on screen).
- `/api/volumes` lists each volume's `display_defaults` (`{"flip_z": true}` for RC2). Settings → Volumes has a Flip Z column, and **Flip Z per volume** under the browser's saved items clears what you set. Tests: `tests/js/test_volumedisplay.mjs` (new, 7), and one case each in `test_display.mjs`, `test_settings.mjs`, `test_service.py` and `test_web.py`.

## 2.46.0 — 2026-11-12

### Your volumes come from the annotation databases you may read

- **When you sign in with Viking, the volumes you see are now the annotation databases your account may read**, not the annotation contexts you may open. A context is a set of images and transforms, and several share one database: RC2's new context is `RC2-Cleaned`, and its database is `RC2`. The grant that opens a volume's data lives on the database, so this is the right gate (James Anderson's request, 2026-11-11), and a renamed or added context no longer changes what you see. The list comes from the identity server route Viking added on 2026-11-11 for this.
- **This is the fix 2.45.1 meant to be.** 2.45.1 looked for the database name in each context record's `metadata`, but 2.45.2's log showed that the signed-in records carry no `metadata` at all. So `RC2-Cleaned`, `RC2-Pitt`, `RC1-Pitt`, `RC1 v2` and `gRPC-RC1-Test` stayed in the "cannot open" list. Nobody lost RC2, because the old `RC2` context still opened it.
- **A database counts only at the OData address we read that volume from.** A second call reads each matching database's OData root, so a test database that happens to be called RC1 opens nothing. If that call cannot be read, the databases match by name, as contexts always did.
- **An identity server without the new route, or one whose answer is empty or unreadable, is asked the old way, by context.** An unreachable server is not asked twice, so an outage still costs one timeout. The service log says which list was read, each change in a user's volumes and where it came from, and why a record was not placed.

## 2.45.2 — 2026-11-12

### The server log says why a Viking volume was not placed

- **A sign-in that lists a volume as one we cannot open now logs why, once per kind of record**: the record's annotation database and server, each against our volumes and their OData roots, and the OData root the record gives. 2.45.1 was meant to open RC2 through its `RC2-Cleaned` context, but the first session refreshed on it (20:43 UTC) still listed `RC2-Cleaned`, along with `RC1-Pitt`, `RC2-Pitt` and `RC1 v2`. The session keeps only the names, so the cause could not be read; this line gives it at the next refresh, without touching any token.

## 2.45.1 — 2026-11-12

### A Viking sign-in finds a volume by its annotation database

- **A volume record from the identity server is now matched by the annotation database behind it, `AnnotationDatabaseName`, when its own name is not one of ours.** Viking now names each record after its annotation context, a set of images and transforms, and several contexts share one database: RC2's new context is `RC2-Cleaned`, and its database is `RC2`. Until now the sign-in tried the record's name and then its annotation server's name, which Viking takes from the first context (`RC2-Cleaned` again). So every session that received the new context, ten since 2026-11-06, listed it as a volume we cannot open. Nobody lost RC2, because each of them still had the old `RC2` record. Once that record is gone, the new one alone now opens RC2. (It did not: the signed-in records carry no `metadata`, so nothing changed; 2.46.0 reads the annotation databases instead.)
- **A matching name is not enough when the record also says where its OData is.** A grant opens the whole volume here, so a test or mirror database that happens to be called RC1 counts only when its `ODataEndpoint` is the root we read RC1 from (scheme, case and a trailing slash don't matter). Otherwise it stays in the unsupported list.

## 2.45.0 — 2026-10-30

### The help beside the readout keeps its own height

- **The dark box behind the mouse and keyboard help, top right of the 3D render, no longer grows with the readout column beside it.** The two share one row, and the help was stretched to the row's height, so with a marker table and the move panel open its box ran 345 px down the render for two lines of text; it now ends after them (43 px at a 1,600 px window). Where the window is too narrow for both, the help still folds into the **?** and opens under the readout, across its width.

### Settings → Volumes: each volume's particulars in one table

- **A new card in the Settings tab lists every volume you may open, a row each**: what Viking calls it, the lab and animal, the pixel size and section thickness in nm, the section count where this server knows it, whether its current section transforms are read here and on by default, the section correction a load gets, its damaged sections, its IPL thickness, and whether it has traced cones or MATLAB's Custom transform. Hover a value for where it comes from.
- **The scale is the one a load reads**: Viking's OData *Scale*, which answered 500 on all eight volumes on 2026-10-19 and answers again (all eight read the stored values: Inferior 7.5 / 90, Temporal 7.5 / 75, Cped 5.315 / 50, the four rabbit volumes 2.176 / 70); the hover says when the stored scale stands in (Nasal by its override, or Viking not answering).
- **Damaged sections** are the volume's, from the set its section correction uses, with no cell loaded: Inferior 22 (396, 915–935), Nasal 48, Temporal 2, Cped 29, RC2 66, RPC1 23, RPC2 39, RC1 none listed. The card shows how many and the first runs; the hover has the whole list and the set (`SliceToVolume1`, built 2026-10-28).
- **IPL thickness** is measured on the row's *Measure* button (about 1.1 to 1.4 s on the server, which fits the volume's INL and GCL surfaces); a volume the Stratification tab already measured shows it at once. Inferior: 27.7 µm along the normals (median), 22.6 to 30.4 µm for 90 % of it.
- New route `GET /api/volumes/{source}/facts` (the scale, where it came from, and the damaged sections; the scale is cached on disk once read, the sets for ten minutes) and `ODataClient.scale_answer()`; the per-cell `/damaged-sections` now shares the volume's lookup (`SbfsemService._volume_damaged`). Tests: `test_corrections.py` +1 (the facts with and without damaged sections, Viking not answering, Nasal's override, the demo), `test_web.py` (the route), `test_settings.mjs` +4 (the rows, the facts, a long damaged list cut between runs, the IPL cell).

## 2.44.0 — 2026-10-30

Four requests from #ai-requests (Crystal and James Anderson, 2026-10-30), built together.

### A click picks the annotation the readout names, and a ring behind the surface is no longer offered

- **The right-click menu, a click and a triple click in the 3D render now pick the annotation the pick readout names under the pointer (2.32.0's rule), instead of the ring whose rim passes nearest on the screen.** Rings are drawn through the surfaces, and since 2.40.0 every ring is at least a pixel tall edge-on, so a ring on the far side of a cell could lie a pixel nearer the pointer than the one under it. The menu put that ring first, and its *Open in Viking* (which opens the exact Location ID) went there. Now:
  - a ring that begins more than 2 µm behind the surface drawn under the pointer is not offered (a surface swells up to 2 µm past its discs);
  - the readout's annotation comes first, and the menu's title names it even with the rings hidden, so *Open in Viking* and the new Copy row act on it;
  - a drawn ring the pointer is plainly on (the only ring within a pixel of it, not behind the surface) is what the readout names, and so what a click picks. Close in, seen from the side, rings stand a section (2 px) apart, and the surface rule alone named one two sections off the ring under the pointer (c943, 31471 for 31428): a triple click could not choose that ring.
- Measured on Inferior Monkey c943 with its rings shown. At a whole cell's zoom, the click's first annotation disagreed with the readout at 59 of 125 points on the surface before, 0 after. Over three views (509 points), the first ring offered began more than 2 µm behind the visible surface at 16 points before, 0 after. On c1178's soma seen down Z, a triple click on section 1241's ring also offered section 1104's, 9 µm behind the surface; now it selects 1241. Close in from the side, all three rings of the Markers check can again be triple-clicked alone.
- The rule is one function for the hover and the clicks (`hoverpick.js` `ringUnder`, `behindSurface`; `Renderer3D._readout`, `_readoutCandidates`). GraphApp and Render compare's panes keep their own rules.

### Copy Location ID and Copy X Y Z in the right-click menu, and the i key

- **When the menu is about an annotation, a Copy row offers its *Location ID* and its *X Y Z*:** Viking's pixels and section with the downsample, the section correction and any manual move taken back, the same text the Markers table copies. Paste them into Viking's *Annotation → Goto Location ID* and *Commands → Goto Location*. Both are frozen at the right click, and the status line names the volume to paste in. One row of two buttons: two rows put the menu's foot 35 px past a 620 px window, and the *Under the pointer* list now shrinks to one row there, not two.
- **`i`, with the pointer on the view, copies the Location ID the readout names**, as `c` copies its Viking X Y Z.

### Flip Z keeps the cell where it is

- **Flip Z mirrored the scene through the volume's section 0 with the camera left where it was**, so a cell at section 1,578 (c943, near +110 µm) moved twice that along Z, out of the picture and to another distance. The camera now moves with the mirror, about the level of the pivot point or, with none, of the orbit target. The cell is drawn upside down where it was and the camera keeps its direction, as MATLAB's flip within the axes does. c943: the middle of its box stays on the same pixel at the same 31.5 µm, where it used to move 279 µm. Render compare's panes have no Flip Z of their own.

### Invert is now Light background

- Display's *Invert* swaps the background, not anything inverted, and sat beside *Flip Z* and the colormap's *Invert map*. It is now **Light background**. The saved setting is still `invert`, so saved sessions and looks keep working.

### Golgi: MATLAB's golgi.m as a look, and an Unlit material

- **A built-in visualization, *Golgi · Flat silhouette from above*:** the surface alone, solid and in one flat color with no light or shade, seen straight down Z in 2D on a light background, as MATLAB's `util/renders/golgi.m` drew a cell. It is the one look that also sets the page's view: it ticks *Light background* and *2D* (a look's new `scene`, which travels in a shared file and is not part of telling which look a cell shows). Each cell keeps its own color; make it black for MATLAB's black on white.
- **A new material, *Unlit*, and an *Unlit* box in the material editor:** the fragment is the surface's own color (or the colormap's), with every light, highlight and reflection left out. The shared material library keeps the flag (`library.py`), and a slice's faded copy keeps it too.

### Tests and checks

- node: `test_hoverpick` 23 (4 new: the ring under the pointer, the whole-cell tie, none, behind the surface), `test_contextmenu` 29 (the readout's annotation first, a surface that carries it), `test_visualizations` 10 (Golgi, the scene, every built-in material is a preset). `tests/unit/test_library_and_cache.py`: the material flags are the browser's.
- `tools/check_contextmenu.py`: the menu on a surface is about the readout's annotation; the Copy row and what it copies; the readout and the menu agree at 12 points; the ring searches wait for the readout and click whole pixels (rings a pixel apart decide by less than one); the triple click's Select menu is checked where two visible rings meet. 132 of 133 pass. The one left, `markerthird`'s count at a whole cell's zoom (three rings offered), fails the same way on 2.43.0.

## 2.43.0 — 2026-10-28

### Damaged sections: read from Viking's correction service, and marked on request (2026-10-28)

- **The client reads each correction set's damaged sections, `CorrectionSet.damaged_z` (field 6, packed `repeated int64`, added to the V2 proto in viking_gRPC_protos `7fceb4e`).** A damaged section is one a volume's slice-to-volume registration was built without (its `NonStosSectionNumbers`). Since service 1.6.0 Viking corrects no other section from a damaged one and gives each its own shift, fitted against the corrected sections either side. `CorrectionSet.damaged` holds the list. A cell's correction status carries it as `section_correction.damaged_z`: `[]` when the volume lists none, `null` when the status does not say. The description kept on disk carries it too; one kept before 2.43.0 reads as not knowing. Live against corrections.codepharm.net 1.7.0 on 2026-10-28:

  | Volume | Damaged sections | Notes |
  |---|---:|---|
  | RC2 | 66 | 792 included |
  | RPC2 | 39 | |
  | Cped | 29 | |
  | RPC1 | 23 | |
  | InferiorMonkey | 22 | 396 and 915–935 |
  | TemporalMonkey | 2 | |
  | RC1 | 0 | Set built 02:38 UTC; its list comes with the next rebuild under 1.7.0 |

  The golden bytes are protoc's, from the new proto.
- **Display → Context → Mark damaged sections, off at every page load, draws a thin magenta ring where each cell crosses a damaged section of its volume.**
  - A solid ring, in the section plane and a little wider than the annotation, rings an annotation on a damaged section.
  - A dashed ring marks where a link between two of the cell's own annotations skips over a damaged section, at the link's place and width there. InferiorMonkey's 916–935 hold no annotation at all; c1178 crosses all twenty by three long links (63 rings: 1 annotation on 915, 62 link crossings).
  - The rings are drawn over everything and never take a click.
  - Each cell's Registration section gets a line: "Crosses 21 of InferiorMonkey's 22 damaged sections: 915–935", with the annotations and links on each section in its hover. A volume that lists none says "No damaged sections listed for RC1".
  - Render compare's panes draw the same rings, each from the copy it draws; a Difference pane draws none. Nothing is drawn on the flattened IPL.
  - The box is the page's, like Pivot and Hold: not saved with the session, and unticked after a reload even where the browser would restore a form. Off, nothing is asked for or drawn.
  - It lives in Display's Context group, beside the INL/GCL boundaries and the vessels, because it is the volume's context. It reaches every cell and redraws without reloading one. The Registration switches above it reload the cell.
  - RC2 c74420 crosses 37 of RC2's 66 damaged sections, 792 among them (5 annotations, 12 links over): 434 rings.
- **`GET /api/neurons/{source}/{id}/damaged-sections`** (new) answers the volume's list, from the cell's correction status or else the set its correction would use, so a copy loaded without a correction answers too. It gives the sections the cell crosses (`z`, `n_annotations`, `n_links_over`), a disc for each (`marks`, in the copy's frame), and a `note` when there is no list. `sbfsem.analysis.damaged` (`crossings`, `find`) is the rule.
- Not a render option: no `GEOMETRY_VERSION` change and no render-schema entry.
- Tests:
  - `tests/unit/test_damaged.py` (new, 7): annotations on a damaged section, links over one, a link stored both ways, a section only spanned, child structures, marks in the section plane at the link's place and width.
  - `test_corrections.py` +2: the protoc golden with `damaged_z`, packed and unpacked; c1178 through the facade with and without its correction, and an empty list.
  - `tests/js/test_damaged.mjs` (new, 7): rings, runs, the panel's words.
  - `test_compare.mjs` +1: off asks nothing; on, one answer shared by the panes; a Difference pane draws none.
- Browser check: `tools/check_app.py --only damaged`, 11 of 11 on a dev server of this tree.
- Docs: user guide (Volume context), `docs/api.md`, `docs/backend.md`.

## 2.42.0 — 2026-10-27

### Section corrections ask Viking's service for the residual field, or nothing (2026-10-27)

- **Every volume is corrected by Viking's residual field now, and the client sends only the two modes Viking's correction service defines: the field (0, left off the wire as protobuf does) and none (1).** Viking removed its curve fit as a default in service 1.5.0 on 2026-10-27, after our 11-cell re-measurement found the field alone as good: mean linked-outline overlap 0.792 against 0.791 for field + fit, with a quarter of the pairs losing more than 0.1 (185 against 733). Its proto now numbers `CorrectionMode` NEIGHBOR 0 and NONE 1 and reserves 2 and 3. Service 1.5.1 (live) answers the old numbers with the field. The announced 1.5.2 brings the fit back as raw numbers for an experiment on damaged sections: 2 the field, 3 the fit alone, 4 the field then the fit. Until now this client sent `curvefit` as 3 (the web default on RC1, RC2, RPC1 and RPC2) and `all` as 0 (the Neitz volumes), so at 1.5.2 those four volumes would have gone to the fit alone, without the field. `CORRECTION_MODES` is `neighbor` 0 and `none` 1, and every request goes through `request_mode`, which yields one of those two or refuses (`tests/unit/test_corrections.py::test_no_request_carries_a_mode_the_service_reserves`). Nothing in the app or library sends 2, 3 or 4. This ends the user's decisions of 2026-09-24 (the curve fit by default) and 2026-10-20 (field + fit on the Neitz volumes).
- **The field goes through `CorrectStructures` on every volume, as production has drawn it since 1.5.1.** Mode 0 has the service map each Location through the StosGroup and sample the field there, with the answer stamp and its kept answer of 2.39.2. `correct_neuron` and the server's provider ask it this way; `fetch_offsets`/`sample_offsets` (`CorrectPoints` at the cell's own positions) stay in the library. Checked live against corrections.codepharm.net 1.5.1 on RC1 c410 (5,525 Locations, set grid16 built 2026-10-27 14:46:59 UTC):
  - `neighbor`, `curvefit`, `all` and `true` each sent 0 and got the same answer, offset for offset: 3,300 moved, median 0.032 µm, at most 3.175 µm.
  - `none` sent 1 and moved nothing.
  - What production sent until now (2 and 3) got the same field from 1.5.1, so the offsets applied, and the surfaces cached under their token, do not change.
  - A raw 9 came back `INVALID_ARGUMENT unknown correction mode 9`, read as an error about that one request.
- **The old names keep working, with no 422.** `curvefit` and `all` (and `Field + fit`, `2`, `3`) from a saved session, Look, workspace, Render compare layer, localStorage, the environment or an API caller are read as `neighbor` (`RETIRED_MODES`). So are a copy tag such as `curvefit.1` or `all.1.m<token>` in `?copy=`, which names the field's copy (`facade.canonical_tag`), and manual moves kept under `curvefit.1` or `all.1`, which join `neighbor.1` (the latest move of an annotation wins, in the browser's `normalizeStore` and the server's `moves_under`). The web defaults (`SBFSEM_SECTION_CORRECTIONS`, `SBFSEM_SECTION_CORRECTIONS_NEITZ`) are `neighbor`; production's unit and secrets set neither. A cell read from a file saved under the fit keeps its own mode in its status, named "Curve fit (retired)" or "Field + fit (retired)".
- **The cell panel's Registration section has no Correction dropdown**: one correction is left, so the switch is all there is, and its help says what the residual field does and what became of Curve fit and Field + fit. Render compare's registrations shrink to four (two where a volume's transforms are not read), the Registrations… sweep starts with all four ticked, and a sweep saved with a retired correction ticks the field's box once. The Position shift's offer reads **Apply residual field**. The help drawing of the three modes is gone.
- **A correction the service refuses is said in the cell's Registration status.** An `INVALID_ARGUMENT` (1.5.0 answered the modes it no longer ran this way) leaves the cell uncorrected with the `unavailable` chip, whose hover says the service refused the request and may have changed what it runs. An answer on disk that the service refuses to confirm is applied with a warning saying so, not with "not answering".
- **The Settings tab's Correction log says why it is empty.** Its card and status say Viking's service no longer runs a curve fit, so no cell corrected now is checked. Each loaded cell is listed as not checked, with that reason. A cell read from a file saved under the fit is still checked.
- Docs: user guide (Registration, Position shift, Manual moves, Registrations, Settings), `docs/api.md`, `docs/backend.md`, `docs/deployment.md`. Tools: `tools/section_corrections.py --mode neighbor|points`, `tools/registration_quality.py` sweeps the four registrations, and the browser checks `check_app.py --only correctionlog,shiftpulls,registrations` (18 of 18 on a dev server of this tree) and `check_dropdowns.py` were rewritten for the field. Tests: the fake service answers 0 and 1 and refuses any other number with INVALID_ARGUMENT, as 1.5.0 did; NONE's request bytes are protoc's, and NEIGHBOR's equal the old golden for an absent mode.

## 2.41.0 — 2026-10-27

### A Depth set by hand costs what the default does (2026-10-27)

- **Display → Annotations → Depth, set by hand (the *one section* button or a typed value), now draws the same triangles as the one-pixel default, not four times as many.** Asked for as "by no means should something that I personally just turn on manually create a huge computational cost." A Depth above a pixel used to build a solid band, with a top, a bottom and two walls. Now the vertex shader that keeps an annotation one pixel tall moves the ribbon's two edges apart along Z by half the Depth, or half a pixel where that is more. Measured in headless Chrome for Testing (Apple M4 Max, Metal), on the annotation layer alone, 1024 × 768 at pixel ratio 2, orthographic, median of 40 frames each read back; triangles drawn a frame, milliseconds a frame, GPU buffers (vertices and index), and the time to build the layer (median of 6):

  | | one pixel | one section, 2.40.0 (band) | one section, now | 200 nm, 2.40.0 | 200 nm, now |
  |---|---|---|---|---|---|
  | RPC1 c2628 (70 nm): triangles | 3.18 M | 25.43 M | 3.18 M | 25.43 M | 3.18 M |
  | c2628 face-on (XY1) | 2.4 ms | 18.9 ms | 2.4 ms | 16.7 ms | 2.4 ms |
  | c2628 edge-on (XZ1) | 2.6 ms | 6.7 ms | 2.5 ms | 7.8 ms | 3.9 ms |
  | c2628 buffers | 85.8 MB | 248.0 MB | 85.8 MB | 248.0 MB | 85.8 MB |
  | c2628 building the layer | 149 ms | 240 ms | 156 ms | 246 ms | 100 ms |
  | Inferior c1178 (90 nm): triangles | 0.31 M | 2.47 M | 0.31 M | 2.47 M | 0.31 M |
  | c1178 face-on / edge-on | 0.6 / 0.6 ms | 1.2 / 1.9 ms | 0.6 / 0.6 ms | 1.2 / 1.8 ms | 0.6 / 0.6 ms |

  The one-pixel layer's triangles are half 2.40.0's 6.36 M because of the next point, not because of a change in what is drawn. Edge-on at 200 nm, c2628 covers more of the screen than at one section, which is the 3.9 ms.
- **Through the surface (the default) and in one color, the annotation layer is drawn in one pass instead of two.** three.js draws a transparent two-sided mesh twice a frame, its back faces and then its front, so that a closed shape blends in order. With no depth written and one color, every fragment of the layer is the same blend, and the same blends come out the same in any order: in the browser check the picture is identical to the pixel, with half the triangles submitted (c2628: 3.18 M against 6.36 M). A layer with colors of its own (Render compare's error per annotation) or with *Through the surface* off keeps the two passes, because there the order changes where rings overlap (7,420 and 7,623 pixels differ in the check's scene). The faded copies outside One slice at a time are one color and write no depth, so they always take one pass.
- **What it looks like: what a band of that depth covered on the screen, but one layer deep.** Compared with 2.40.0's band at one section, 0°, 2°, 5°, 10°, 20°, 45° and 90° above the section plane and 0.008 and 0.03 µm a pixel, drawn opaque so that only the outline counts. On c2628's traced outlines at most 0.02 % of the band's pixels are missing. On c1178's rings none are missing edge-on, 0.3 to 0.4 % at 10° and 0.4 to 0.6 % at 20° to 45° (one- or two-pixel slivers at each ring's sides), and nothing is drawn outside the band. At a slant the strip covers the band's top and near side together (the stroke times the sine of the slant plus the depth times its cosine); `check_renderer --only edgeon` measures that at 0°, 10° and 45° for 50 to 500 nm.
- **A ring's ends, seen edge-on, are the band's square ends.** Where a ring runs along the line of sight, one slanted strip is only a diagonal of the band's end, and each end lost a notch half the stroke deep: stacked rings showed a sawtooth, 1.8 % of the band's pixels on c1178. There the strip's inner edge is now moved onto its outer edge (where the ring runs within 17° of the view, and fully within 9°). Edge-on nothing is lost, and nothing changes face-on or more than 17° above the plane. Traced outlines are left as they are: there the move cost 6 to 9 % of c2628's band, against 0.02 % without it.
- **Below opacity 1, an annotation with a Depth now shows at the opacity set.** A band's top and bottom overlapped, so at the default 0.85 it read nearly opaque. Face-on on the dark page, c1178's rings had a mean color of (245, 204, 1); now it is (217, 182, 4), the same as the one-pixel default and the flat ribbon. Where the strip folds over itself near a ring's ends it is two layers deep, so it shows a little lighter there. At opacity 1 there is no difference in color.
- A display setting: no surface is rebuilt, and `GEOMETRY_VERSION` and the render options are unchanged. Picking, Render compare's panes (which use the one-pixel default), the faded copies and GraphApp (one-pixel lines) behave as in 2.40.0.
- Browser checks: `check_renderer --only edgeon` 153 of 153, with new checks for 50, 70, 90, 200 and 500 nm (as many triangles as the default; each side of a ring as tall as a band at 0°, 10° and 45°; a ring edge-on fills its rectangle to its ends, 0.985 without the move), the faded copy of a 70 nm Depth, and one pass against two. `check_app --only annodepth` 14 of 14, with *one section* and a typed 200 nm on c943 (the default's triangles, in one pass, taller edge-on, and the summary says so).

## 2.40.0 — 2026-10-27

### Annotations stay in view edge-on, one pixel tall, by default (2026-10-27)

- **Seen edge-on in Orthographic view (XZ, YZ), every ring and traced outline is now a hairline one pixel tall, at any zoom, instead of vanishing.** Asked for as "add some thickness by default so that when in orthographic view annotations do not disappear. make it the smallest thickness possible." An annotation is drawn flat in its section plane, so edge-on the old default had no height to draw: on RPC1 c2628 seen along −Y at 0.01 µm a pixel it added 0 pixels to the picture, and now it adds 105,381 (259,536 at 0.05 µm a pixel, along X). The pixel is one CSS pixel (two device pixels on a Retina screen) and is worked out again for every frame, so it stays a pixel while you zoom: half a pixel either side of the section plane is a hair at any zoom, and the annotation is still drawn in its plane, not as a slab. Face-on nothing changes: c2628 seen along Z draws the same pixels as before at every zoom tried (1,358,209 of them at 0.01 µm a pixel).
- **Display → Annotations → Depth: 0 now means that one pixel, and *flat* is a choice of its own.** A larger Depth still wins where it is more than a pixel, and a Depth under a pixel (a 70 nm band zoomed out) is drawn a pixel tall rather than vanishing. The buttons under Depth are **one pixel** (the default), **flat** (the ribbon with no height, which vanishes edge-on, as every annotation did before) and **one section**. **A workspace, a saved session or a look that stored Depth 0, which was the default until now, gets the pixel**: before this release 0 could not say whether it was chosen, so it is read as the default it was. The hover help says so.
- **It costs what the flat ribbon costs, not the 4× of a band.** The ribbon keeps its triangles; three bytes a vertex tell the vertex shader which way each edge lies, and it moves the two edges of the ribbon half a pixel apart along Z, each the way that adds to the ribbon's width on the screen. Moving one edge up and the other down whatever the view cancels the ribbon's width at one slant, where half of every ring vanishes: tried in the browser check, at 11.3° above the plane and 0.02 µm a pixel both halves of a ring showed in 101 of 240 columns, and at 45° and 0.1 µm a pixel in 72 of 240, against all 240 for the flat ribbon and for the rule shipped. Measured in the app's browser (Chromium, Apple GPU, 1024 × 768 at pixel ratio 2, orthographic, median of 40 frames each read back), triangles drawn a frame and milliseconds a frame:

  | | flat ribbon (before) | one pixel (now) | 70 nm band |
  |---|---|---|---|
  | RPC1 c2628 (4,029 annotations, 3,978 outlines, 1.59 M outline points): triangles | 6.36 M | 6.36 M | 25.43 M |
  | c2628 face-on (XY1) | 2.2 ms | 2.2 ms | 12.9 ms |
  | c2628 edge-on (XZ1) | 1.0 ms (draws nothing) | 2.1 ms | 5.4 ms |
  | c2628 buffers on the GPU | 38.1 MB | 47.7 MB | 95.4 MB |
  | c2628 building the layer (median of 6) | 106 ms | 121 ms | 218 ms |
  | Inferior c1178 (2,434 annotations, 180 outlines): triangles | 0.62 M | 0.62 M | 2.47 M |
  | c1178 face-on / edge-on | 0.4 / 0.4 ms | 0.5 / 0.6 ms | 1.0 / 2.0 ms |

  Edge-on the one-pixel layer costs about what it costs face-on, because there is now something to draw there.
- **Everywhere the annotations are drawn as rings**: the 3D render, Render compare's panes, and the faded copies outside One slice at a time. GraphApp already draws them as one-pixel lines. Picking is unchanged (it works on the rings' own geometry, in screen space). A display setting, so no surface is rebuilt and `GEOMETRY_VERSION` is unchanged.
- Tests: `tests/js/test_state.mjs` (+2: a display saved with Depth 0 and no *flat* takes the pixel; *flat* rebuilds the rings). New browser checks: `tools/check_renderer.py --only edgeon` (105 checks: a ring and a traced outline in orthographic view at 0.005, 0.02, 0.1 and 0.5 µm a pixel and pixel ratios 1 and 2; edge-on lit across their width and one to two device pixels over a CSS pixel tall while *flat* draws nothing; lit across it at 0.5°, at the slant where a one-way lift cancels and at twice it, both halves where the stroke is a device pixel or more and never fewer pixels than flat; face-on the same pixels as flat; a 70 nm band 35 CSS pixels tall at 0.002 µm a pixel and one at 0.5; the inverted white viewport; the faded slice copies; a renderer of another size). `tools/check_app.py --only annodepth` (10 checks on c943, dark and light page: the default draws edge-on in Orthographic XZ1, *one pixel* is the Depth set, *flat* adds no pixel and says flat, *one pixel* puts it back, a Render compare pane draws edge-on; `--shots DIR` writes the pictures).

## 2.39.3 — 2026-10-26

### A finished surface downloads however long it takes, and a failed download says so (2026-10-26)

- **A surface of millions of triangles is no longer cut off part way down and started again every 20 seconds.** Each poll of a build had 20 s in all, its download included, so a big surface on a slow link never arrived. RC1 c9025 under Hybrid at Voxel 0.02 µm (8,539,810 triangles, a 154 MB reply, 50.4 MB on the wire) was built in 40.9 s on 2026-10-27. The page asked for it four times, and nginx logged each try ending after about 20 s with 15.3, 11.7, 12.6 and 12.7 MB sent. After a minute the page gave up and said it had "lost contact with the server … while c9025 build was running. It may still finish there", although the build had finished. Now the 20 s limit applies to the answer beginning (its headers) and to any pause in its body, and a body that keeps arriving is read to its end. The minute without an answer that ends a follow is counted from the last bytes received, so time spent downloading never counts toward it.
- **While a surface downloads, the busy line and the progress card count it**: "downloading the surface, 23 of 154 MB", with the bar filling on Render compare's card. The size comes from the reply's own header, because through nginx the reply is compressed and has no Content-Length.
- **A download that stops for 20 s is dropped and asked for again; after three, the banner says "Download failed."** The message says the surface was built on the server, gives its triangles, its size and how much of it arrived, and does not say the build may still be running. Apply now asks again for a cell whose draw failed even when its settings are unchanged; before, it answered "Those cells already use these settings", although the banner said to press it. Stop, and unloading the cell, end a download in progress instead of leaving it running behind the page. The banner no longer adds a second period to a message that is already a sentence.
- **The server was not the slow part.** Measured on 2026-10-27 at 04:56 UTC with the same finished c9025 reply: on the box, the app sends it in 0.22 s, and nginx (gzip level 1) sends it as 50.4 MB in 2.68 s (18.8 MB/s). From this Mac through an SSH tunnel to nginx it took 11.7 s (4.3 MB/s). The browser had received about 0.7 MB/s. nginx and the serve path are unchanged.
- Tests: `tests/js/test_polljob.mjs` (+11) runs streamed replies through the poll: a download longer than the limit read in one poll; two 80 s downloads that break off and a third that comes whole (2.39.2 called that lost contact); a stalled download asked for again; three broken tries ending in a DownloadFailedError with the size; a server going silent after part of the surface; Stop and an unloaded cell aborting the request itself; progress with the header's size. All 11 fail on 2.39.2's front end. `test_meshbinary.mjs` checks the header's size against the server-made fixtures, and `test_compare.mjs` the card. New browser check `tools/check_app.py --only download` (15 checks): with Chrome throttled so c943's 1.6 MB surface takes 7.5 s against a 2 s limit, it lands from one download that is never cut off, the busy line counting; a body held back after 300 kB ends in "Download failed." naming c943's 88,372 triangles and 1.6 MB, and Apply then draws it.

## 2.39.2 — 2026-10-26

### A correction kept on disk follows the service's answer stamp (2026-10-26)

- **A cell's Curve fit or Field + fit correction kept on disk is now checked with Viking's correction service on each load, and asked for again only when the service's answer would differ.** This follows [Viking-Server]'s advice for protocol V2: equal `AnswerStamp`s mean an identical answer. Until now a kept answer was keyed on the service version and the set's build time, plus the cell's own annotation stamp from OData. Two cases went wrong. That stamp does not see a deleted annotation, so after a delete a cell kept a correction fitted to annotations that are gone. And a rebuilt field asked for the curve fit again, although the fit does not use the field. The stamp's annotation fingerprint moves on a delete. It names the field's build time only under Field + fit (`all`), so a rebuilt field asks for Field + fit again and leaves Curve fit answers kept. A restart of the service moves nothing.
- Each load of a cell whose correction is on disk now asks `GetAnswerStamp` before using it. Measured from the Mac against corrections.codepharm.net (service 1.4.0), 8 loads per row, median: RC1 c410 under Curve fit 0.046 → 0.211 s and under Field + fit 0.046 → 0.138 s; Inferior c1178 0.009 → 0.140 s and 0.010 → 0.117 s. `GetAnswerStamp` alone took 0.09 to 0.16 s (median), and a fit that is asked again 5.2 to 7.1 s. On the production server, 2.39.1 → 2.39.2: c410 0.123 → 0.242 s and 0.124 → 0.221 s; c1178 0.024 → 0.135 s and 0.025 → 0.126 s; `GetAnswerStamp` alone 0.08 to 0.09 s, a fit asked again 4.6 to 6.2 s.
- While the service is paused or holds the volume, or when it cannot give the stamp, the answer on disk is applied unchecked, and the Registration chip says why, as before. An unreachable service or volume is paused or held by the existing rules. Any other error from `GetAnswerStamp` is not held, and the next load asks again.
- After the upgrade each cell is asked for once more, on its next load (5 to 10 s): answers kept under the old key are not read. A cell whose volume the service cannot reach at that moment is drawn uncorrected until it is loaded again. This happened to Inferior c16137 and c1178 on the deploy's own reload ("volume mapping temporarily unavailable", 04:02 UTC on 10-27); loaded again at 04:11, both were corrected.
- Library: with a `cache`, `fetch_structure_offsets` and `correct_neuron` keep the answer together with its stamp (key `structures-v5`) and check it with `GetAnswerStamp`. `CellCorrection.stamp_error` says why a kept answer was used unchecked. The cell status's `service_version` is now that of the service that made the answer, from its stamp. Removed, since only the old key used them: `service_stamp`, `stamp_version`, `CorrectionsProvider.service_stamp` and the `service` argument of `fetch_structure_offsets`.
- Tests: `tests/unit/test_corrections.py`'s fake service now stamps its answers as V2 does (service version, the field's build time for `neighbor` and `all`, fingerprint, watermark). New tests: a changed fingerprint asks for the fit again, while an equal stamp (or a restart) keeps the answer. A rebuilt field asks for `all` again but not for `curvefit`. A stamp the service cannot give leaves the answer on disk applied, with each kind of failure's pause or hold (an exception, the volume unreachable, the service gone). The restart test written for the old key's fallback is replaced. 3 of 3 new tests fail on 2.39.1's client. 59 tests in the file.

## 2.39.1 — 2026-10-26

### Section corrections are applied again: the client speaks Viking's protocol V2 (2026-10-26)

- **From 2026-10-26 15:13 UTC until this release, every cell was drawn without its section correction**, in every mode and on every volume. Viking's correction service (corrections.codepharm.net, now version 1.4.0) retired its protocol V1 without an announcement, and every V1 call answered `UNIMPLEMENTED Service is unimplemented`. Production logged 49 `section correction (…) not applied: ListCorrectionSets … UNIMPLEMENTED` lines by 02:33 UTC on 10-27 (Temporal Monkey, RC1, RC2, Inferior Monkey c16137 and c1178, …). Each cell's Registration chip said "Not applied" with that error. A cell loaded since then is corrected again when it is next loaded.
- `sbfsem.io.corrections` now calls `Viking.SectionCorrectionServiceTypes.gRPC.V2.AnnotateSectionCorrections`, with its field tables rewritten from `section_correction_v2.proto` and `Common/geometry.proto` (positions and offsets are `Vector2`s; a request names its set as a `CorrectionSetId`). Every mode is wired as V1's modes map onto V2's `CorrectionMode` (the user's decision of 2026-10-26, while James Anderson decides whether to drop CurveFit): none 1, neighbor 2, curvefit 3, all 0. All is V2's default, so a request that leaves the mode out asks for it. `CorrectPoints` answers its sections in request order without their Z; an answer with another count of sections is refused rather than matched up wrongly. Answers kept on disk keep their keys: the V1 answers were made by older service versions, and the key names the mode, not its number.
- `ListCorrectionSets` now names each set's sections, replacing `GetCorrectionManifest` and `ListCorrectedSections`. In the library, `CorrectionSet.sections` holds them, `CorrectionsClient.manifest` is gone, and `corrected_sections` reads them from the set list. V2 names no annotation watermark and no vote minimum for a set, so `CorrectionSet` drops `annotation_watermark` and `min_annotation_votes`, and the Registration chip's help no longer says "from the annotations as of …". New: `CorrectionsClient.answer_stamp` (V2's `GetAnswerStamp`: the service version, the field's build time, a fingerprint of the structures' annotations), also given with each `correct_structures` answer in `attrs["stamp"]`. The cache is not keyed on it yet. `tools/section_corrections.py` shows the service version, the rebuild's progress and each set's sections. In cell mode it adds the answer's stamp.
- Checked against the live service (1.4.0) before the release: all six calls (`GetRebuildStatus`, `ListVolumes`, `ListCorrectionSets`, `GetSectionCorrection`, `CorrectPoints`, `CorrectStructures`) and `GetAnswerStamp`. RC1 c410 under Curve fit: 5,525 Locations in 6.3 s. A point on a section with no map comes back zeroed and untrusted.
- Tests: `tests/unit/test_corrections.py`'s golden bytes are now protoc's (libprotoc 29.3, `--encode`) for eleven V2 messages, the `CorrectStructures` request and answer among them, which were assembled by hand before. Its fake service speaks V2. It adds checks of the service name and mode numbers, the sets' sections, a refused short `CorrectPoints` answer, and the answer stamp (57 tests).

## 2.39.0 — 2026-10-23

### Keep listed outlines withdrawn: the fix belongs in Viking's correction service (2026-10-23)

- **The Keep listed outlines switch of 2.38.0 is gone, from the Registration panel, the API and the library** (the user's decision, 2026-10-23). The cause is Viking's curve fit itself, which takes a traced outline's centroid as a point of the process, so the fix belongs in the section-correction service rather than in a partial undo on our side (which put back only the outlines our correction log lists, while Viking's fit still used their centroids for their neighbors). The c16137 case went to [Viking-Server] with a proposed rule: keep a curve-fit move of a closed curve only if it does not lower the curve's overlap with the closed curves linked to it. In that case, soma outline 1337465 on section 547 was moved 0.58 µm under Field + fit, to the midpoint of its neighbors' centroids. That lowered its overlap with 548 from IoU 0.94 to 0.84 and with 546 from 0.81 to 0.76.
- **What stays:** 2.36.0's outline check in the correction log still lists such outlines (Settings → Correction log, the cell panel's Position shift), and every correction mode draws as it did in 2.37.1. To see an outline where Viking draws it, set the cell's Correction off, or to Residual field, which moves a whole section together.
- `keep_outlines` is no longer read: a `POST /api/neurons` or bulk SWC export that still sends it is answered as without it, and a saved session that carries the choice restores without it. The copies `<mode>.<0|1>.k` are not made again. Removed from the library: `sbfsem.io.corrections.uncorrect_outlines`, the `keep_outlines` arguments of `correct_neuron`, `SbfsemService`, `load_neuron` and `copy_tag`, and `PullScan.kept`. `tools/check_app.py --only correctionlog` keeps reading only c1178's own rows when other cells are loaded on the server.

## 2.38.0 — 2026-10-22

### Keep listed outlines: the traced outlines the correction log lists can stay where Viking draws them (2026-10-22)

- **A switch under the Registration panel's Correction, Keep listed outlines, off by default** (the user's choice of the three measured in 2.36.0). Viking's curve fit takes each traced outline's centroid as a point of the process, so where an outline takes in a lobe the next one is moved off the membrane it lines up with (Inferior Monkey c16137's soma outline 1337465 on section 547: 0.58 µm under Field + fit). Ticked, under Curve fit or Field + fit, the outlines the Correction log lists stay where Viking draws them, node and outline, and every disc, every other outline and every synapse keeps the correction; under the residual field it is greyed out. The chip beside it counts them (`1 kept`) and its hover names them, the Registration header adds `1 outline kept`, the cell panel's Position shift line says they are kept, and their arrows show no correction move.
- **Why only the listed ones** (measured post hoc on 8 cells, Field + fit, `docs/context/correction-outlines-2026-10-22.md`): on RC1 c410 it keeps the 400 linked outline pairs the fit lines up better by more than 0.1 of overlap and cuts the 318 it lines up worse to 196 (RPC1 c430 270 → 193, Inferior c1178 14 → 4), with the median link step at the fit's (c410 0.121 → 0.118 µm). Keeping every outline would give up c410's 400 real fixes. Viking's own fit still took a kept outline's centroid as a point for its neighbors: only the kept outlines go back.
- Checked on this build with c16137 under Field + fit and the current transforms: the copy `all.1.k` keeps exactly 1337465; its node is 0.387 µm in X and 0.430 µm in Y from the plain copy's, its outline's centroid the same, and 546's outline is unchanged; the correction moves 1,949 annotations instead of 1,950.
- **It is another copy of the cell** (`copy_tag` `all.1.k`, `curvefit.0.k`; a mode without a curve fit keeps the plain tag), so its surfaces are keyed apart by the correction's token and no surface of the plain copy changes: no `GEOMETRY_VERSION` bump. The choice is per cell, saved with the session, undone with Undo, and carried by the bulk SWC export (`keep_outlines=`). The Correction log lists such a copy apart, its mode `Field + fit · kept`, with the same rows as the plain copy (what Viking's correction did), each one it keeps marked `kept`; `/registration-quality` counts `outlines_kept`. Render compare names the tab's copy `… + Field + fit, listed outlines kept`; its registration choices stay the plain eight.
- API: `POST /api/neurons` and the bulk SWC export take `keep_outlines` (absent: the server's default, off). The load summary's `section_correction` adds `keep_outlines`, `n_kept` and `kept_outlines`, and the kept outlines are left out of `n_moved` and the sizes; `/correction-log` and `/correction-pulls` add `keep_outlines` and `n_kept`, and `kept` on each outline row. Library: `sbfsem.io.corrections.uncorrect_outlines` (the correction taken off given outlines; the `CellCorrection` keeps their offsets in a `kept` column, not applied), `correct_neuron(..., keep_outlines=False)`, `SbfsemService(keep_outlines=False)` and `load_neuron(..., keep_outlines=None)`, `copy_tag(mode, live, keep_outlines=False)`, `PullScan.kept`.
- Docs: `docs/user-guide.md` (Registration, Position shift, Correction log), `docs/api.md`, `docs/backend.md`. Tests: `tests/unit/test_correction_checks.py` (the listed outline put back, node and outline, a disc and the other outlines still corrected, the token changed), `tests/unit/test_corrections.py` (a c1178 load from the cassette that keeps outline 39957: its node and outline where the registration drew them, every other annotation corrected, the copy `all.0.k`, the log, the nodes, the shift summary and the registration quality; the option off and under the residual field), `tests/unit/test_web.py`, and `tests/js` (`regstatus`, `registrations`, `exports`, `appcore`, `session`, `settings`). `tools/check_app.py --only correctionlog` now reads c1178's own rows when other cells, or a copy that keeps outlines, are loaded on the server too (11 of 11 on this build; `shiftpulls` and `registrations` passed unchanged).

## 2.37.1 — 2026-10-22

### Closed curve draws a link between two shapes that miss each other as one run, not two slabs (2026-10-22)

- **A Viking link across skipped sections between two shapes that do not overlap drew two flat-ended slabs joined to nothing.** Closed curve fills the sections a link skips by blending the two ends' signed distance maps; when the ends do not overlap the blend comes out empty half way, and the nearer end was carried across each section instead. On Inferior Monkey c1178 (Field + fit, live registration) traced outline 49506 on section 936 links to disc 224559 (r 0.40 µm) on 914, across 916–935, where the volume has no annotations at all, 5.2 µm sideways: the raster filled the disc's circle on 915–924 and the outline on 925–935. (The thin straight tube beside them is the Display → Skeleton overlay along the same link.) It has been so since 2.4.0 made Closed curve draw a mixed cell's discs and follow outline-to-disc links; Join bodies at 5 µm had tied the small slab to the soma, at 0 it showed.
- **Such a pair is now drawn as a run**: both ends moved toward each other along the line between their centroids, morphing from one to the other on the way, and each section given the part of the run within one section of its plane, the two traced sections included, as a link between two discs is drawn (for two circles it is exactly that disc run, to the pixel). Pairs that overlap keep the plain blend, bit for bit: aligning them was measured worse at rebuilding traced outlines.
- Measured at 0.1 µm, Join bodies 0 (bodies; mean deviation from the annotations): c1178 2 → 1, 0.0794 → 0.0800 µm, every changed voxel inside that span's window on sections 914–936 and the surface elsewhere unchanged; RPC1 c2628 (Curve fit), 36 such spans of 334, 96 → 89, 0.1228 → 0.1196; RC1 c410, 13 of 193, 59 → 53, 0.0624 → 0.0620; Hybrid's outline half on c410 (6 spans) 36 → 33, 0.0640 → 0.0638. RPC2 c774 and Inferior c16137 have none. No voxel is taken away anywhere. Measured and turned down: one swept shape per section (c2628 100 bodies) and the run kept off the traced sections (c2628 91, c410 56).
- `GEOMETRY_VERSION` 7, so stored surfaces are built again once (the same surface for a cell with no such span). New: `closed_curve.link_run_masks`; `interpolate_masks` no longer takes `keep`. Docs: `DEVIATIONS.md` §3.6a, `docs/user-guide.md` (Closed curve). Tests: `tests/unit/test_closed_curve.py` (a linked pair that misses drawn as a run, two circles' run against the disc run, the c1178 case in small as one body with an overlapping pair still the plain blend, and the run's reach onto traced sections against the whole-box raster at three tile sizes; 6 of 6 fail on 2.37.0, the c1178 case on its body count, 2 for 1).

## 2.37.0 — 2026-10-22

### Render compare's panes turn about a point you choose too (2026-10-22)

- **2.34.0's pivot point now works in every Render compare pane.** Point at the cell in a pane and press **P**, or right-click it → **Rotate about this point (P)**. As in the 3D render, it goes to the middle of the annotation there, so a process turns about its own axis. The annotations come from the copy of the cell each layer was built from, and the overlay's from its own. Before, P in a pane did nothing and the menu left the item out. **With Sync cameras the panes share one camera, so they share one pivot**: set in any pane, every pane turns about the same point with an amber ring on it in each; let go in one (P, the menu, Reset view, the cube's house, the point leaving the picture, a zoom out past 4×), every pane lets go. **Without Sync each pane keeps its own**, and P over a pane sets or lets go of that pane's alone. Turning Sync on gives every pane the first drawn pane's pivot, or none, since that pane's camera becomes everyone's. The label **Rotating about a point** sits under the grid's view cube (in that pane's corner with the cube hidden); without Sync, when only some panes have one, it names them. A click on it, or Esc, lets go of every pane's. Hiding a layer keeps it: the point is on the cell, which the other layers still draw. A pane framed for a new load after the pivot was set takes Sync's pivot, and putting the grid back after Maximize keeps it.
- The cube's turns needed no change: with Sync the shown pane turns about its pivot and Sync carries the rest, and without it each pane turns about its own. The browser check measures it below.
- How: `pivot.js` `pivotAtPointer` (where P puts the pivot in any renderer, now shared by the 3D render's `pivotAt` and the panes), `CompareView.pivotAt`, `_pivotCells`, `_pivotChanged` (Sync's one pivot), `_quietPivots` (framing and Sync set pivots without carrying them), `clearPivots`, `pivotKey` (P with the keyboard elsewhere goes to the pane under the pointer), `_pivotUi` (the label), and `Renderer3D.pointerInView`. Docs: `docs/user-guide.md` (*Render compare*, *The pivot point*; *Where a turn pivots*), the Pivot box's hover help. Tests: `tests/js/test_pivot.mjs` (+4, `pivotAtPointer`: 21), `tests/js/test_compare.mjs` (+5 on a renderer stub that keeps a pivot: Sync's one point set from any pane and let go in all, the label and where it sits, Maximize and back, Reset view and the house, each pane's own without Sync and Sync on again, P snapping to the copy's annotation, a late framing, P from elsewhere on the page: 173). `tools/check_app.py --only comparepivot` (new, 33 checks with a real mouse on c943 in two panes: P on a thin process sets one pivot on its annotation in both, a ring in each and the label under the cube; drags in either pane, a Shift-drag, a cube edge, XY1 and a cube drag, each with Sync on, and drags in either pane, a cube corner, XY1 and a cube drag with Sync off and a different point in each pane, moved the pivot 0.00 px in each pane; the right-click items, P, Reset view, Esc and the label let go as above). On this tree: `check_app.py --only compare,pivot,comparecube,comparepivot` 96 of 96.

## 2.36.0 — 2026-10-22

### The correction log lists the traced outlines the curve fit moved off the outlines linked to them (2026-10-22)

- **Why Inferior Monkey c16137's soma outline on section 547 sits off where Viking draws it.** Viking's curve fit (Curve fit, and Field + fit, the Neitz lab default) takes an outline's centroid as a point of the process. On 544–546 the soma's outline takes in the base of a process (a 12–14 µm² lobe), so 546's centroid sits 1.16 µm from 547's though 547 lies inside 546, and the fit put 547 at the midpoint of its neighbors' centroids: 0.58 µm toward the lobe (0.64 under Curve fit), off the membrane. The two outlines differ in radius by 1.1×, so the log's 4× rule could not see it.
- **A second check now lists such outlines.** An outline is listed when the correction moved it 0.25 µm or more, where Viking draws it at least 80 % of it (of the smaller of two) overlaps the outlines linked to it, and the move took it at least 0.2 of the way off them (the overlap lost, as a share of what the same move takes from a circle of its area lying on a copy of itself, so a soma and a thin process read alike). Each row says why: **shape** (toward a linked outline whose centroid moved with its shape), **slide** (toward one that is this outline displaced) or **other** (carried along with the process, often after a pull toward a soma). A move that brings an outline onto its neighbors, as the fit does for c16137's 1337447 on 539 (overlap 0.917 → 0.989), is never listed.
- **The thresholds come from 11 cells' 7,545 outlines** (the 19 cells of the 2026-10-20 registration measurement plus RPC1 c2628). Below 0.1 µm the fit's outline moves raise their overlap more often than not (37–41 % lower it); from 0.25 µm three in four lower it. 0.8 is the one-third quantile of the overlap of the outlines the fit left nearly alone. 0.2 sits in the trough between the moves that helped and the 728 of 857 that hurt. Under Field + fit it lists 368 outlines (196 shape, 24 slide, 148 other): RC1 c410 130, RPC1 c2628 111, RPC1 c430 77, Inferior c1178 22, RC2 c5106 21, c16137 1. Of 28 listed outlines drawn and looked at, none was a move onto its neighbors; the weakest are giant somas moved a fraction of a micron.
- Where: the Settings tab's **Correction log** has a second table (a cell's first 10 rows, *Show all* for the rest; *Overlap* traced → moved to three places, *Off*, *Toward*, *Step µm*, *Why*), and the cell panel's Position shift section a second line (the first 12 IDs and how many more; the shut section counts `N off`). The ratio box does not change them. `GET /api/correction-log` and `/correction-pulls` carry `n_outlines`, `n_outlines_moved`, `outline_moves` and the `outline_rule`; `/registration-quality` and `tools/registration_quality.py` count `outline_moves`. The scan runs with the pulls' at each curve-fit load: 0.5 s on c2628's 3,978 outlines, 0.2 s on c410's 1,957. No correction changed.
- **Measured for the user's decision, not shipped:** leaving outlines where Viking draws them under the fit. Leaving every one gives up real fixes (on RC1 c410 the fit raises 400 linked outline pairs' overlap by more than 0.1 and lowers 318). Leaving only the listed ones keeps nearly all of those, cuts the worsened pairs (c410 318 → 196, RPC1 c430 270 → 193, c1178 14 → 4) and keeps the median link step at the fit's (c410 0.121 → 0.118 µm). Tables in `docs/context/correction-outlines-2026-10-22.md`.
- New: `sbfsem.analysis.correction_checks` `scan_outlines`, `outline_overlaps`, `registered_rings`, `circle_loss`, `OutlineMove` and the `OUTLINE_*` thresholds; `settings.js` `outlineTitle`, `outlineRuleText`, `outlinesHelp`, `OUTLINE_CAUSES`. Docs: `docs/user-guide.md`, `docs/api.md`, `docs/backend.md`. Tests: `tests/unit/test_correction_checks.py` (circles by hand: the lobe, a misregistration fixed, short and poor-overlap moves, each cause; c16137 measured, `tests/fixtures/correction_outlines_c16137.json.gz`; a loaded cell; the three endpoints), `tests/js/test_settings.mjs`, and `tools/check_app.py --only correctionlog` and `--only shiftpulls` (20 checks, run against this build with c1178 under Field + fit).

## 2.35.0 — 2026-10-22

### One slice at a time under one rule: the slice at full strength, everything else of the cell faint (2026-10-22)

- **"De-emphasize the other objects in ±z slices … (make opacity 0.05 what they currently are). This is not happening."** It was happening, but only to the Position shift's own arrows and rings: on Inferior c1178 at section 1090, 81 of the 90 drawn arrow vertices off the plane were at 0.06. The cell's surface (and its annotation rings, wireframe, skeleton) stayed at full strength through every section, so looking down Z the slice was lost in the cell. And the two controls overlapped: **Sections each side** decided which sections were drawn at all (the rest hidden), and **Off the plane** faded the ones it drew to 0.06, so widening the window added arrows almost nobody could see ("extremely subtle changes").
- **Now one rule covers the whole cell.** The slice is the plane's section and **Slice ± sections** either side of it (new, 0 by default). Everything in it is drawn at full strength: the plane's own arrows and rings in the selection's yellow, those of the slice's other sections in the red marker's color above and the blue one's below. **Everything else of the cell is drawn at Outside the slice of its opacity** (new, 0.05 by default; 0 hides it, 1 draws it as strong as the slice), in the same red above and blue below. That covers the other sections' arrows and rings, which are no longer hidden past a window, and the cell's surface, annotation rings, annotation wireframe, skeleton and synapses. The surface keeps its own color only in the band the slice cuts through it (one section, 90 nm on Inferior, at Slice ± 0). The two controls replace *Sections each side* and *Off the plane* (new display keys `shiftSliceSpan` and `shiftOutside`; the old `shiftWindow` and `shiftSliceDim` are no longer read, so every cell starts at ± 0 and 0.05). On c1178 at section 1090: 17 arrows in the slice, the other 2,085 at 0.05. The right-click menu measures only to the slice's arrows, not the faint ones. **Others when selected** is hidden while the slice is on, since the slice has its own emphasis and that slider did nothing there.
- How: each drawn part of the cell is cut to the slice by two clipping planes, and a faded copy above and below it is drawn over the same geometry (`Renderer3D.setSliceFade`, `_slicePlanes`, `sliceGhosts`; it rides on the per-cell Z range's planes, so it follows a volume offset and Flip Z, and the copies are never picked and write no depth). `shiftlayer.sliceFade` gives the slice's Z span, half a section out from its sections; `sliceTint` now colors every mark in five ranges; `windowAt` hands the renderer the draw range and, apart, the range the menu picks from. Render compare's panes color their arrows by the same rule. Their surfaces are not faded: there the surface is what is compared.
- **Original rings is the switch for the selected annotation's ring too** ("while Original rings is not selected, I see the original ring for just one annotation"). With the rings off, a selected (or red or blue marked) annotation shows its arrow alone, and nothing is fetched for a closed curve's outline. **Arrows** does the same for its arrow.
- Help: the slice's, Slice ± sections', Outside the slice's and Others when selected's hover texts, and the slice's drawing (yellow on the plane, red above, blue below, faint past the slice). Docs: `docs/user-guide.md` (*One slice at a time*, *The selected annotation's own arrow*). Tests: `tests/js/test_shiftlayer.mjs` (the five-part tint, `sliceFade`, the fade kept through a slider drag and taken away out of slice mode and when the layer goes, the ring and arrow gates: 41), `test_shifts.mjs` (the keys), `test_fatlines.mjs` and `test_compare.mjs` (the draw and pick ranges). `tools/check_shifts.py` on a dev server: `--only slice` 7/7 (every arrow drawn above 0, only the slice's picked), `--only slicecolors` 7/7 (the five colors, the surface cut to seven sections at ± 3 with two faded copies a part, whole again out of slice mode), `--only focus` 12/12 (no ring with Original rings off).

## 2.34.0 — 2026-10-22

### Turns keep what you are looking at in the picture: a pivot point you choose, and a depth measured again (2026-10-22)

- **Zoomed in on a cell, a turn could throw what you were looking at out of the picture.** Every turn of the 3D view (a drag with or without Shift, Ctrl or Cmd/Alt, its glide, the arrow keys, q and e, the view cube) pivots about one point on the line through the middle of the picture, and its depth was set only by a wheel step or a right-press over a surface. Zooming in over empty space keeps the last surface's depth, and Orthographic never moved it, so after zooming in past a thin process the pivot lay well behind it. Measured on Inferior Monkey c943 (perspective, a 1,134 × 679 px view), the pointer held still 80 px beside a thin process: after 17 wheel steps the process was 5.1 µm from the camera and the pivot 23.1 µm behind it, and a 60 px drag (about 32°) moved the process 1,561 px, off the picture (40 px beside it: 189 px). **A turn now measures the depth again as it starts** (the depth of what is in the middle, as the view cube's turns already took it) when the pivot is more than a quarter of the picture's half height off it, which means a quarter turn would carry what is in the middle more than a quarter of the picture away. The same drags then moved the process 144 px and 31 px, in view. A view framed by Reset view is far inside that line (c943: 0.49 µm off of 12.1; c1178: 50.4 µm off of 216.7), so its turns are exactly as before; the browser check presses after Reset view and finds the pivot where Reset put it, to 1e-9 µm.
- **What remained was a process away from the middle swinging about the middle** (the 144 px), the worse the larger the view. **You can now put the pivot on it**: point at it and press **P**, or right-click it → **Rotate about this point (P)**, or tick **Pivot** in the toolbar (beside View cube) and click it. On a cell it goes to the middle of the annotation there, so a process turns about its own axis (pointing just beside a thin process finds the nearest annotation within 24 px; close up on a soma, where that middle is more than a quarter of the picture from the point, the point itself). Every turn then swings the camera and its target rigidly about it, so it keeps its pixel and its distance (0.00 px in the browser check, over each of the nine): the plain, Shift, Ctrl and Alt drags, the arrow keys, q and e, the view cube's drag, faces and quarter turns, and the viewpoint buttons. An amber ring marks it (drawn over the render, so never in a snapshot or a video) and an amber **Rotating about a point** label sits under the view cube, whose hover help says how to turn it off. Zooming in keeps it. It turns off with P, Esc (after the selection: one Esc per thing), a click on the label, unticking Pivot, Reset view, a jump to an annotation or Flatten IPL, and by itself when the point leaves the picture, when the view is zoomed out past 4× the scale it was set at, or when its cell is hidden; the status line says which. Flip Z and a volume offset carry it with its cell. It is the page's alone, never saved with the session or a workspace (Hold's lesson, 2.30.2). Not in Render compare's panes.
- **On a 620 px window a cell's right-click menu ran 6 px past the bottom** once it had the new item: the list of what is under the pointer gave way only down to four rows (96 px). It now gives way down to two (48 px), as its own rule says (the list before the menu's items).
- New: `static/js/pivot.js` (pure: when a pivot lets go, `pivotEnds`; where P puts it, `pivotPlace`; when a turn's depth is stale, `staleDepth`), `Renderer3D` `setPivot`, `clearPivot`, `armPivot`, `togglePivot`, `pivotPoint`, `onPivotChange`, `onPivotRequest`, `_swingRig`, `_swingTo`, `_freshenTurnDepth`; `app.js` `pivotAt`, `pivotChanged`, `hoverCells` (the readout's cells, shared). Docs: `docs/user-guide.md` (*Where a turn pivots, and choosing the point*; the key table; View cube), the Pivot box's and the label's hover help, `p` in the controls line. Tests: `tests/js/test_pivot.mjs` (new, 17: the rules, the measured cases and the edges; it caught an inverted condition that snapped to another cell's annotation). `tools/check_app.py --only pivot` (new, 43 checks with a real mouse on c943: the depth setup and the drag, P and the ring, nine kinds of turn each keeping the pivot's pixel to 1.5 px, every way it lets go and is kept, the Pivot box's click, the right-click items, the stored session and a reload, Flatten IPL). Unchanged and passing on this tree: `check_app.py --only viewcube,orbit,keys,hover,blind,graphapp,comparecube,compare` (`undo` passed on a second run; its first missed one timing), `check_renderer.py` 72/72, `check_contextmenu.py` 128/128.

## 2.33.1 — 2026-10-22

### A browser check for Flatten IPL (2026-10-22)

- **`tools/check_app.py --only flatten` drives Display → Flatten IPL 1:1 on Inferior Monkey c943**, which 2.33.0 had checked by hand. With the cell's rings and skeleton and the INL and GCL sheets shown, it reads the numbers from the page's renderer. Ticked, the INL sheet's 9,401 vertices lie at Z = 0 and the GCL's 9,817 at 27.6566 µm, the volume's median thickness from `/ipl-thickness`, which the note under the box gives as 27.66. The surface (40,689 vertices) moves from Z 134.78–144.08 to −50.19 to −39.27 µm and the skeleton from 135.54–143.82 to −49.99 to −40.05, their X and Y unchanged to the bit; c943 lies beyond the INL, so its depth is negative. The rings are not drawn. A click on the surface writes its depth (−48.15 µm, the hit's own Z to 0.006 µm) and "Viking — (the IPL is flattened)". Export → OBJ asks for `ipl_flatten=true` and `ipl_method=normal` and names the file `c943-ipl-flat-27.6566um.obj`; the check catches `api.download`, so nothing is fetched or saved. Unticked, the surface, the skeleton and both sheets come back to the bit (least, greatest, count and sum of their Z), the rings with them, and the export is `c943.obj` again. Opening GraphApp turns flattening off and draws the cell in its own Z; a reload of a flattened page starts with the box unticked, before and after Restore; in Cped the box is greyed with "This volume has no IPL boundary markers". 31 of 31 on this tree; on 2.32.1's front end (`4716c96`) it fails at its first check, since that page has no such box.

## 2.33.0 — 2026-10-22

### Cells drawn on a flattened IPL, at 1:1 (2026-10-22)

- **Display → Context → Flatten IPL 1:1 draws every cell with its volume's INL and GCL flat** (the second stage of James Anderson's request in #ai-requests, approved by the user the same day). Each point's Z becomes its IPL depth, measured as Settings → IPL depth measured says (along the layers' normals unless switched), times the volume's median IPL thickness along the normals: the INL lies at Z = 0 and the GCL at that thickness in every volume, and X and Y do not move, so the view stays 1:1 and Z reads as depth from the INL in µm. The thickness is one number per volume (the user's choice), so cells of one volume share one axis: RC1 15.6 µm, Temporal 23.8, Inferior 27.66, Nasal 28.7, RC2 42.1. Where a cell's own IPL is thinner or thicker than the median, it is squeezed or stretched by that ratio. The INL and GCL sheets lie flat at 0 and at the thickness, and the skeleton, the synapse markers (their centers moved, their shapes unbent) and the vessels follow. Rings, outlines, the annotation wireframe, Position shift arrows, manual moves, markers and a cell's Z range belong to sections, so they are not drawn while the view is flattened, no annotation can be chosen on a flattened cell, move mode waits, and GraphApp turns flattening off. The Neitz volumes have their GCL at smaller Z than their INL, so a monkey cell is drawn the other way up when flattened; Flip Z turns it back. Off at every page load, and off in Cped, RPC1 and RPC2, which have no boundary markers.
- **Every figure and file says what it was scaled by.** The note under the box gives each volume's thickness; a Snapshot carries the same lines in a strip under the picture; the pick readout gives the clicked point's depth from the INL instead of Viking coordinates; a mesh or wireframe export of a flattened cell is flattened too, named `c16137-ipl-flat-27.6566um.obj`, with the thickness and what Z is in its comments (OBJ, PLY), a binary STL's header, GLB `extras.sbfsem` or DAE `contributor/comments`. SWC and JSON exports keep Viking's positions.
- **Measured on Inferior c16137** (222,112 vertices, the surface cached): 332 ms for the flattened surface along the normals and 220 ms along Z, against 209 ms unflattened; no vertex lacked a depth. Flattened, its dendrites lie 11.6 to about 16 µm from the INL and its soma reaches 36.1 µm, past the GCL at 27.66; turned off again, every layer is back to the µm it had.
- **The library, the API and the app all default to off** (ground rule 1). `IPLBoundaries.flatten(xyz, method, thickness_um)` and `meshops.flatten_ipl(mesh, boundaries, method, thickness_um)` take the thickness or default to `IPLBoundaries.median_thickness_um`, and the column as the library's method; MATLAB's `flatten_render` (the fraction itself on Z) is unchanged. The routes take `ipl_flatten` (default false): mesh and mesh-job, the mesh exports and `mesh.glb`, skeleton, synapse markers, the boundary sheets and the vessels; a flattened mesh carries `ipl_flatten_um`, `ipl_flatten_method` and `ipl_flatten_dropped` and no `mesh_id`; a volume with no boundary markers is a 400. The schema declares it (`render_schema` `ipl_flatten`, view scope, not a cell's render option); render-prefs takes it and never stores it. DEVIATIONS.md §5.18 records it as an addition.
- Tests: `tests/unit/test_ipl_flatten.py` (new, 14: two parallel planes tilted 20°, where every flattened Z is the point's distance from the INL along the normal, exactly, at every depth; planes that are not parallel, against the exact fraction times the thickness along the normals and along Z; a GCL below the INL; no depth and a bad thickness; a mesh, its dropped vertex and its note; the library's defaults; each marked volume's median; off by default everywhere; Cped, RPC1, RPC2 refused; the mesh, export, sheet, skeleton, synapse and render-prefs routes); `test_render_schema.py` and `test_web.py` updated; `tests/js`: `test_renderoptions.mjs` +1, `test_exports.mjs` +1, `test_display.mjs` +2. Checked in the browser on a dev server with Inferior c16137: the sheets at 0 and 27.657 µm, the surface and skeleton flattened, rings not drawn, the readout, the export link and file, the snapshot caption, GraphApp turning it off, and the round trip back.

## 2.32.1 — 2026-10-22

### Restore brings an Orthographic view back at its own scale (2026-10-22)

- **A session saved in Orthographic view, GraphApp's or the 3D render's, came back zoomed in after a reload and Restore, by a different amount each time.** An orthographic view's zoom is relative to a frustum sized from the shown cells' extent, and Restore puts the saved view up before any cell is in, when that frustum is the empty scene's 10 µm. As each cell landed, the frustum grew and, since 2.30.1, the zoom grew with it to keep the scale on screen, so the empty scene's scale was the one kept. Measured with c943 beside c21768 in GraphApp: saved at 0.283 µm a pixel, back at 0.0318 (8.9x in, the cells' 88.9 µm frustum over the empty 10). The restore's end would have put the saved view back, but it compared zooms and so took the grown one for a view the person had moved. With one cell landing before the other, the factor was that cell's extent instead, hence a different zoom each time. Now `Renderer3D.cameraState()` also saves how many microns an orthographic view's upper half shows (`halfHeightUm`), `restoreCamera` puts that back whatever the frustum is at the moment, and `sameCamera` compares that rather than the zoom when both views carry it. Measured after the fix: saved 35.569 µm (0.1131 µm a pixel), restored 35.569 (0.1131). A session saved by an earlier build, which has only the zoom, comes back right once its cells are in (0.2827 saved, 0.2827 restored). Undo puts the scale back the same way. A container that had no size while cells came in (another tab in front) now keeps the scale too when it is shown.
- Tests: `tests/js/test_appcore.mjs` +1 (the same view at the same scale, whatever its zoom; fails on 2.32.0's `appcore.js`). `tools/check_app.py --only orbit` +4 (the saved scale while the restore waits on its build and once the cell is in, turned and untouched): 13 of 13.

### Every tab reads the same way, and the "3D render | GraphApp" pair shows which look is on (2026-10-22)

- **Only the look shown is filled now.** The pair's frame took the fill whenever either of its tabs was shown, so "3D render" and "GraphApp" both read as chosen. The frame is now a faint outline that is never filled, and each of its two buttons behaves as every other tab does.
- **Under the pointer every tab takes the accent outline**, the pair's two included (they had none), and its text brightens. The tab shown is filled, its text in the full ink color, with an outline clearer than before (30 % of the way from the line color to the ink, where it was the line color itself). The accent outline replaces it on hover.
- **The thick white outline is gone.** It was the browser's own focus ring, drawn round the tab last clicked, which still held the focus, at a later key press or a return from another window, and only then. A tab clicked with the pointer now lets the focus go. A tab reached with the keyboard shows the accent ring the app's other controls use (2 px), and Enter or Space keeps it there. The pair is as tall as a lone tab (33.1 and 33.2 px).
- Tests: `tools/check_app.py --only graphapp` +3 (a clicked tab lets the focus go; only the look shown is filled, not its partner or the frame; the pair's tab under the pointer takes the accent outline): 39 of 39 with the marker check below. Checked in the browser in the dark and light themes.

### GraphApp's palette leaves out the selection markers' colors (2026-10-22)

- **No cell in GraphApp takes the blue of the marker below a selection, nor the yellow or the red.** 2.30.0 moved the palette's blue (hue 205) from first to third, so the third cell shown still wore it, 0.031 from the blue marker in OKLab (a just-visible difference is about 0.02). The palette also held a yellow (55, 0.045 from the yellow marker) and a red (350, 0.088 from the red). It is now eight pastels: green, peach, magenta, lavender, pink, mint, violet and lime (hues 140, 25, 300, 255, 325, 165, 280, 110). Each is at least 0.126 from every marker, none is a blue (180° to 250°), and none is one that the renderer would call yellow or red when it picks a marker's color. The first four, the cells most often shown together, are at least 0.138 from each other. Pastels of one lightness run out of room after that, and the last four sit 0.044 to 0.069 from an earlier one; the old palette's ten had a pair 0.056 apart. The first two cells keep their green and peach.
- **In GraphApp the markers judge a cell by its GraphApp color.** On a cell drawn yellow in the 3D render, GraphApp's yellow marker turned cyan and the blue one pink, whatever the cell's color in GraphApp. Now they stay yellow, red and blue there, since no GraphApp color is near one of them. The 3D render keeps its rule.
- Tests: `tests/js/test_graphapp.mjs` +1 (every palette color at least 0.12 from the three markers in OKLab, none blue, none read as yellow or red, the first four at least 0.13 apart), which fails on 2.32.0's palette at hue 205. `tools/check_app.py --only graphapp` +1 (the yellow marker on a cell yellow only in the 3D render). `tools/check_renderer.py` 72 of 72.

## 2.32.0 — 2026-10-22

### The pick readout follows the pointer, in the 3D render and in GraphApp (2026-10-22)

- **Over the view, the readout at the top left names the annotation nearest the pointer, and changes as soon as another one is nearer**: its cell, its position in µm, its Viking X Y Z (Viking's own place: the section correction and any manual move taken back) and its Location ID with the volume. Nothing is drawn to show which annotation it is; selecting is for that. Before, the readout changed only on a click, and named the clicked surface point and the annotation within 5 µm of it.
- **In the 3D render it is the annotation nearest the point of the surface under the pointer**, and that point is read from what was drawn: the surfaces are drawn again into the pointer's one pixel, each fragment writing its distance along the pointer's ray (`Renderer3D._surfaceDepth`), 0.7 to 0.9 ms on 3 million triangles, where a CPU ray costs 19 ms on 1.8 million. Discs alone were not enough: on Inferior Monkey c16137 at 0.09 µm a pixel, of 398 points on its surfaces, they named an annotation more than 5 µm from the surface point at 23 (a soma's surface swells up to 2 µm past its discs, so a ray met none of them there, and a thin process passing a few pixels in front took the readout from the soma under it). Read from the surface, none of 208 points that show a surface is more than 1 µm out. A surface counts when it is at least half opaque (they are 0.92 by default). A cell drawn as rings, a skeleton or a surface mostly seen through is named by the first disc the pointer's ray meets in front of any surface, each disc reaching 0.5 µm across and 0.1 µm up and down to stand for the tube around it (linked annotations of c943 and c1178 are one 0.09 µm section apart in Z, and 0.9 to 1.0 µm apart in X and Y at the 90th percentile). Away from every cell, the readout names the annotation nearest the pointer on the screen.
- **In GraphApp it is the dot nearest the pointer**, the one a click there selects (of dots within half a pixel of each other, the one nearest you). Over 300 points beside the dots of two cells, the dot named was never more than 0.502 px farther than the nearest.
- **A click leaves the readout to the pointer**, and still makes the clicked cell the list's selected row. A selection, and a synapse clicked in GraphApp, write the readout as before, and it stays until the pointer reaches another annotation. Moving off the view leaves the readout as it was, so its fields can still be clicked to copy; `c` with the pointer on the view copies the annotation under it. A cell's annotations are fetched the first time the pointer crosses the view with the cell shown, once for each load of it. A lookup takes 0.2 ms over 3,516 annotations (median) and 4.3 ms over 300,000 (node), at most once a frame and only while the pointer moves with no button down.
- Tests: `tests/js/test_hoverpick.mjs` (19 cases: discs face-on and edge-on, a stack from above and from the side, the gap between linked discs, the surface rule, GraphApp's tie); `tools/check_app.py --only hover` (11 checks with real mouse moves: the readout against a ray's surface point in the 3D render and against every dot projected in GraphApp, a click, moving off the view), which fails 7 of 11 on 2.31.1. `tools/check_renderer.py` 72 of 72, `tools/check_contextmenu.py --only leftpick` 8 of 8, and `tools/check_app.py` 244 passed with the sections after a lost Chrome connection run again one at a time, all passing (113 checks). Its `comparetoolbar` fails one check alike on 2.31.1: the Render compare text row moves beside the controls at 1,849 px, where the check expects about 1,650.

## 2.31.1 — 2026-10-22

### Reset view frames a cell drawn only as its rings beside other cells' surfaces (2026-10-22)

- **Reset view, `m` and the viewpoint buttons now frame a cell whose build made no surface.** Such a cell is drawn only as its rings, nodes or annotation wireframe. The scene's extent counted surfaces and skeletons, and fell back on rings only when no cell had a surface at all, shown or hidden. So beside any other cell with a surface, Reset view framed that cell and left this one out of sight. A cell that shows no surface or skeleton of its own now counts by its shown rings, annotation wireframe or GraphApp drawing. With the other cells hidden, Reset view frames it alone; before, it framed the hidden cells' surfaces. Measured with c10912 built empty beside c943 and c21768: before, Reset view, `m` and XY1 each left c10912's rings out of view, and with the two surfaces hidden the extent did not contain them (its diagonal was 0.43 of theirs). Now all three put c10912 and both surfaces in view, and hidden, the extent is the rings' own box. A cell with a surface is still framed on it alone: its own rings never widen the view. In Render compare, a pane's annotations now count beside its surfaces in the same way.
- **2.31.0 shipped half of this and could throw.** Its commit took in this change's `addToScene` hunk, which calls `Renderer3D.showsCell`, but not the renderer's half. On 2.31.0, when a build came back empty into a view that showed no cell, the cell's rings were drawn but not framed. Its render error read "renderer.showsCell is not a function" in place of the empty build's own message, and that load skipped the session save and the GraphApp drawing. Measured with `--only blind`: 10 of 16, and 2.30.2's own two checks of that framing fail too. Builds that made a surface were not affected, nor was a load into a view that already showed something. The load now frames such a build with Reset view's own `resetView`, because the cell is in the scene's extent. 2.30.2's `Renderer3D.frameCell`, which framed the extent with the cell added, is gone. `showsCell` says whether the cell shows anything, so a build that left nothing drawn still moves nothing.
- `Renderer3D._refreshBoundsIfBare` is now `_refreshBounds(map, key)`. It measures the extent again when a surface or skeleton comes or goes, and when the rings, wireframe or GraphApp drawing of a cell without a shown surface does. Tests: `tools/check_app.py --only blind` +4 (Reset view, `m`, a viewpoint button on a view never framed, and Reset view with the two surfaces hidden): 16 of 16; all 4 fail on 2.30.2's front end (12 of 16). `tools/check_renderer.py --only layers` +2, and the old check that "with a surface the rings do not move the bounds" is now about a cell's own rings: on 2.30.2, 30 of 32 with the 2 new checks failing. On this release `check_renderer.py` passes 72 of 72, and `check_app.py --only blind,hold,graphapp,orbit` 67 of 67.

## 2.31.0 — 2026-10-22

### IPL depth measured along the layers' normals, and the IPL's thickness in µm (2026-10-22)

- **The viewer now measures IPL depth along the INL and GCL surfaces' normals, for every volume** (James Anderson's request in #ai-requests: depth by projecting onto each layer, and thickness besides the fraction). An annotation's depth is its distance from the nearest point of the fitted INL surface, and the IPL's thickness through it is that plus its distance from the nearest point of the GCL surface; the fraction is the one over the other. Until now depth was measured straight along Z, as MATLAB does, between the two surfaces' heights above and below the point: no layer was assumed flat, but Z was taken for their normal. It changes the Stratification tab, its PDF and workbook, Color by IPL depth, Clip IPL and a clipped export. **Settings → Rendering → IPL depth measured** switches back to the column, kept in this browser; switching it measures again at once, the chart and every cell colored or clipped by depth.
- **What moves in published numbers** (60 × 60 columns at five depths over each volume, both layers' markers within 25 µm): the depth as a percent of the IPL by 0.02 to 0.21 % at the median and 0.13 to 1.1 % at the 95th percentile (RC1 least, RC2 most; at most 3.9 % in Nasal Monkey's steepest corner), and a cell's median by 0.2 % or less on 11 cells of four volumes. A histogram's mode can step to the next bin where two bins are nearly equal (Inferior c16137: 56.1 % along Z, 52.4 % along the normals). **Thickness is where it bites**: along Z a tilted IPL reads 1/cos(tilt) too thick, 0.1 % (RC1) to 2.4 % (Inferior Monkey) at the median and up to 15 % (RC2). Along the normals the IPL is 15.6 µm thick at the median in RC1, 23.8 in Temporal, 27.7 in Inferior, 28.7 in Nasal and 42.1 in RC2. An annotation whose nearest point on a layer lies past the edge of that layer's fit has no depth this way and counts as outside the surfaces (on 11 cells, at most 15 of 10,518; the column 9).
- **Every figure says how its depths were measured**: the line under the Stratification chart and the PDF ("depth along the layers' normals", or "depth along Z (MATLAB's column)"), the workbook's settings and each cell's sheet. The per-annotation table (the workbook's sheets and the PDF's data pages) gains **depth (µm)** and **IPL thickness (µm)**, measured the same way as the percent. Render compare's report has no IPL depth in it (its panes never clip or color by depth), so it is unchanged.
- **Each volume's thickness**: under the Stratification chart, each shown volume's IPL along the normals (the median, the range of 90 % of it, and where it is thinnest) and how much thicker it reads along Z. `GET /api/volumes/{source}/ipl-thickness` has it in full: the statistics along the normals and along Z, their ratio, the thinnest and thickest columns, each layer's tilt, the angle between the two normals, and the map. Cped, RPC1 and RPC2 have no boundary markers, so their depth controls stay off, as before.
- **The library and the bare API keep MATLAB's column** (ground rule 1): every function that measures IPL depth takes `method="column"` (the default) or `"normal"` (`IPLBoundaries.depth`, `BoundarySurface.nearest`, `thickness_summary`; `ipl_depth`, `annotation_depths`, `synapse_stratification`, `branch_stratification`, `clip_mesh_by_stratification`, `flatten_render`, `strata_cdata`), and the routes take `ipl_method` (the mesh and export routes, stratification, synapse stratification, the strata exports), `column` unless asked. The schema declares it (`render_schema` `ipl_method`, app default `normal`, not a cell's render option: the page sends it with a render that clips or colors by depth). Both methods read the same fitted surfaces at the same heights; the nearest point is a Newton solve on them, exact in one step on a plane. Cost: 0.13 s for 200,000 mesh vertices and 0.81 s for 1.5 million (the column 0.04 and 0.30 s); a cell's annotations under 15 ms. DEVIATIONS.md §5.17 records it as an addition.
- Tests: `tests/unit/test_ipl_normal_depth.py` (new, 15: parallel tilted planes, where the two fractions agree and the thickness differs by cos θ; planes that are not parallel, against the exact distances; a GCL below the INL; concentric spheres, 30 µm thick everywhere along the normal and thicker along Z off the axis; a real fit against a dense sampling; a nearest point past the fit's edge; the library's and the API's default is the column, by signature and by behavior; the table's µm columns; the thickness summary of tilted planes and of the five volumes; the routes); `test_stratification_export.py`, `test_render_schema.py` and `test_web.py` updated; `tests/js`: `test_settings.mjs` +1, `test_exports.mjs` +1, `test_renderoptions.mjs` +1. Checked in the browser on a dev server: Inferior c16137 and c21768's chart in both methods, the setting rebuilding only the colored cell (`ipl_method=column`, then the tab's cached surface on the way back).

## 2.30.2 — 2026-10-22

### Hold starts off at every page load; a cell built without a surface is framed on what it draws (2026-10-22)

- **Display → Axis limits → Hold belongs to the page, not to the saved session.** It is off whenever the page loads, and Undo and Redo still carry it within the page. It was saved with the session in this browser, so a Hold ticked once came back on every later visit (before Restore, from the panel's saved state, and again with it). Every cell loaded after that stayed where the camera was: off screen, with nothing on the page to say why, until Reset view. That is what made Temporal c162392 load blank for a colleague in #ai-requests. A session this browser stored before 2.30.2, and a workspace document saved with Hold ticked, now open with Hold as the page has it; saving a workspace leaves Hold out. A saved view needs no Hold, since a restore puts its camera back either way, and none of the 22 workspaces saved on the server had it ticked (17 stored it off, 5 predate it).
- **A build that makes no surface frames what it draws.** Since 2.26.1 a surface that lands in a view showing no cell frames it. A cell whose build came back empty (every fallback included, or in expert render mode) and drawn only as its rings, nodes or skeleton was left out of sight. It is now framed with the scene, as a surface would be. Reset view's own framing would not have been enough: its bounds leave a cell's rings out while another cell has a surface, and with it c10912's rings stayed out of view beside c943 and c21768. `Renderer3D.frameCell` frames the scene's bounds together with the cell's shown layers, as `framePoints` does for the waiting points. A cell that draws nothing moves nothing, and Hold still keeps the view.
- New: `session.withoutPageState` (what the browser stores, what a workspace document carries, and what a restore of either reads), `Renderer3D.frameCell`. Docs: `docs/user-guide.md` (Axis limits; framing during a load), Hold's hover help. Tests: `tests/js/test_session.mjs` (new, 4: the stored session leaves Hold out and keeps the crop; one stored with Hold ticked is read back without it; the undo history keeps it; the copy leaves its input alone), 3 of them fail on 2.30.1's `session.js`. `tools/check_app.py --only hold` +6 (the stored session leaves Hold out; after a reload it is off before Restore and after it; a session stored with it ticked restores with it off, so a cell loaded into a view that shows nothing is framed) and `--only blind` +4 (a build answered empty, every fallback's too, draws only the cell's rings, frames a view that showed nothing with the rings in view beside two cells with surfaces, and is kept by Hold): 21 of 21, and 7 of the 10 new checks fail on 2.30.1's front end (the other 3 check the setup).

## 2.30.1 — 2026-10-22

### An old page shown from the browser's cache reloads itself; Orthographic keeps its scale when a cell is hidden; Open in GraphApp frames a cell out of view (2026-10-22)

- **A page the browser showed from its own copy, of a build the server no longer serves, reloads itself once before drawing anything.** A tab the browser reopened at start-up (or reached by Back) ran its cached copy's older code: a restored tab had no GraphApp | 3D render pair the day after 2.28.0, and no banner offered a reload. The page is sent `no-cache`, but browsers use their copy for restored tabs and Back without asking, and the redeploy watch compared the server's answers only with each other, so a page that *started* old took the server's new build as its baseline and never saw a change. Reproduced in headless Chrome (back/forward cache off, the path a restored tab takes): after a restart into a new build, Back showed the page as `7fb9202e60fd` while the server served `211cbcc116d2`, and no banner came in 30 s. Now a page that came from the browser's copy (`transferSize` 0, or Back) asks `/api/build`, and when the server's build is another it reloads once; the tab notes the build it reloaded for (`sbfsem:stale-reload`, listed in Settings), so if a cache between it and the server hands back the old page again, the update banner says so instead of reloading again. A page the server just sent asks nothing (`settings.js` `staleStart`, `fromBrowserCache`).
- **In Orthographic, showing or hiding a cell keeps the scale and where everything else is drawn.** The orthographic view's size followed the shown cells' extent, so hiding one zoomed the view in about the old center. With c943 beside c21768, hiding c21768 went from 0.318 to 0.040 µm a pixel and moved c943's center from (219, 220) to (−763, −202), off screen, where showing it again put it back. A cell that was shown seemed to vanish until another was shown (Temporal c5885 beside c16137). It is the view the cell was seen in that a show or hide now keeps (`_updateOrtho` `keepScale`, the orthographic camera's zoom moved with the size); in perspective nothing changes, and turning Orthographic on still frames. **Reset view in Orthographic takes a zoom back**: after ten wheel steps in, it left the view at 0.034 µm a pixel where framing is 0.318; it now resets the orthographic zoom.
- **Open in GraphApp frames a cell the view does not show**, as Reset view would, and as 2.26.1 frames a cell built into a view that shows nothing. Open in GraphApp hides every other cell, so from a view on them, or from the list's right-click menu with the cell off screen, GraphApp opened on nothing. A view that shows any of the cell is left as it is, and so is one Held (Display).
- Docs: `docs/user-guide.md` (the restored session, the view toolbar, GraphApp). Tests: `tests/js/test_settings.mjs` +1 (when a page reloads, says so, or is left alone); `tools/check_app.py --only graphapp` +7 (Orthographic hide keeps the scale and the other cell's place; Reset view takes a zoom back; Open in GraphApp keeps a view that shows the cell and frames one that does not), 35 of 35, and 3 of them fail on 2.30.0's front end; `--only blind` 7 of 7. The stale page was checked before and after with a headless-Chrome script (Back after a restart into a new build).

## 2.30.0 — 2026-10-22

### GraphApp: the rings as thin as can be drawn, and a first color that is not the blue marker's (2026-10-22)

- **GraphApp's rings and traced outlines are lines**, as thin as anything drawn and still shown: one pixel at any zoom and from any side. They were a flat band 0.06 µm wide with no height. Zoomed out to a whole cell (a few tenths of a µm a pixel), that band was a fraction of a pixel and broke up. Seen edge-on (XZ, YZ), it had no height and was not drawn at all. Now a ring seen from the top is a one-pixel circle, and from the side a one-pixel line at its section, so a stack of sections reads as a ladder (checked on c943 from the top and from XZ1). The 3D render's rings keep their stroke and depth, set in its Display panel. A selected ring's highlight is still a tube 2 px across, its dot as before. Selection works as it did: it was measured on screen from each ring's center and radius, not from the band.
- **The first color in GraphApp's palette is green, no longer blue.** A lone cell, or the first one loaded, takes it. It was hue 205, a pastel next to the blue marker's #8fd0ff (hue 205 too), so the annotation below the yellow one could not be told from the cell. Green, 140, is the hue in the palette farthest from all six marker colors: the yellow and its cyan, the red and its orange, the blue and its pink, at least 49° from each. The blue moves to third place. The rest of the palette is unchanged.
- New: `Renderer3D._ringMesh` `lines` and `_ringLines` (one vertex a sample, one segment to the next, the same draw-call split as the bands); a ring's `stroke` is 0 for lines, and the highlight reads it with `??`. Docs: `docs/user-guide.md` (GraphApp, its Rings control), `DEVIATIONS.md` 5.16, the Rings hover help. Tests: `tests/js/test_graphapp.mjs` +1 (the first color at least 45° from every marker's; fails on 2.29.0's palette); `tools/check_app.py --only graphapp` +2 (GraphApp's rings are closed lines while the 3D render's are bands; the first cell's color is not the blue marker's), 29 of 29.

## 2.29.0 — 2026-10-22

### GraphApp: one click selects an annotation, and its dot is lit with its ring (2026-10-22)

- **In GraphApp a single left click selects**, as MATLAB's GraphApp did: there a click in Data Cursor mode named the node it landed on (`GraphApp.m` `onUpdateCursor`, its ID and section). The web GraphApp had kept the 3D render's triple click. One click now selects the annotation or synapse under the pointer and names it in the readout; a click on the line between dots selects the branch; a click on nothing lets go; the clicks after the first of a double or triple click on the same spot do nothing more. Everything a selection does is the same as in the 3D render (another annotation of the volume becomes the red marker above the yellow one or the blue one below, ↑/↓, Esc, Hide above / below). The 3D render keeps its triple click. The hint under the view says *click select* in GraphApp.
- **The click takes the nearest dot**, as MATLAB's Data Cursor snapped to the nearest node, not the branch the dot lies on and not its neighbors (`markers.js` `dotChoices`). The triple click's rule, every ring within 1.5 px of the nearest plus the branch beside it, opened a chooser of four annotations for a click 0.7 px off a dot of c21768 at the whole cell's zoom, where neighboring dots lie 2 px apart. A choice is offered only for dots within 0.5 px of the nearest, which lie on top of each other on screen (a process seen end-on).
- **A selected annotation's dot is drawn in its highlight's color, with the same emphasis as its ring**: yellow for the selection, red and blue for the markers, the slot's color for every annotation of a z-slice, and on a Find ID or a menu row's preview. The dot is a solid dot inside a wider additive glow and settles with the ring (`highlight.js`): chosen, its core is as wide as the ring's tube (at least 6 px, twice the dots' Marker size) in a glow three times that at 0.3 opacity; settled, 0.8 of it in a glow twice that at 0.2. Measured on c943: 7.7 px in 23.1 px at 0.3, then 6.2 px in 15.4 px at 0.2 once settled. The dot is GraphApp's: the 3D render hides it and GraphApp shows it again, without redrawing the highlight.
- New: `markers.js` `dotChoices`, `DOT_TIE_PX`; `Renderer3D` `_highlightDot`, `_sizeHighlightDot`, `_dotHighlights` (a highlight drawn before its cell's GraphApp drawing takes its dot when the drawing arrives), `_graphNode`, `_dotBase`; `onSelectRequest` carries the look. Docs: `docs/user-guide.md` (GraphApp), `DEVIATIONS.md` 5.16. Tests: `tests/js/test_markers.mjs` (+1: c21768's click, dots on top of each other, a synapse's dot, the branch between dots). `tools/check_app.py --only graphapp` +5 with real clicks on c21768 (one click on a dot selects it with no chooser; its dot in the ring's color; hidden in the 3D render and shown again; a click on nothing lets go; a triple click selects once), 27 of 27; `tools/check_contextmenu.py --only markers,candidates` and `--only markerthird` (the 3D render's triple click and markers) and `tools/check_renderer.py` 70 of 70 pass.

## 2.28.0 — 2026-10-21

### GraphApp: the 3D view's second look, as MATLAB's GraphApp drew a neuron (2026-10-21)

- **The tab row's first tab has two buttons, 3D render and GraphApp** (the user's design of 2026-10-21, for people used to MATLAB SBFSEM-tools' GraphApp; asked for in #ai-requests, where *Open GraphApp* only opened the Network tab). GraphApp shows the same cells, camera and zoom on black with no surface: each cell's skeleton in a near-white, a dot at every annotation and the annotations' rings in a pastel of the same hue, a fixed palette of GraphApp's own (the 3D render's colors are left alone; the list's dot shows the GraphApp color while it is shown). The list and its eyes are shared; the cell panel keeps Skeleton check and Registration; the 3D render's technique, Display panel, context sheets, vessels and Position shift step aside. **Switching either way is a flip of two layers** (`Renderer3D.setLook`: every cell's 3D render objects in one group, its GraphApp objects in another), 1 to 2 ms with a frame drawn on this Mac (44 ms the first time, the shaders compiling); each cell's GraphApp drawing is made in the background once its 3D render is drawn.
- **Everything a former GraphApp user would look for** (an inventory of `GraphApp.m`, 921 lines): the unfinished (red), terminal (blue) and off-edge (MATLAB's navy, lightened) annotations; Color segments with a Colormap, each unbranched segment and its dots in a color of their own, the same each time; a dot at every annotation with Minimal / Medium / Large (MATLAB's `.` markers drawn at a third of their size: 1.5, 3, 4.5 px); synapse dots in their types' colors, and a click on one names the synapse, its type, its annotation and the cell it links to (`c21768 · synapse 9329 RibbonPre · link c58387`); Find ID taking a Location ID, then a synapse's structure ID, flying there with it ringed in yellow. Each control has its hover help and is kept in this browser. No MATLAB keys and no `h`: the view's own keys and the hover help stand.
- **Isolate.** GraphApp's right click is short: *Isolate cN* (hide every other cell; untick to show them again as they were), *Open in Viking* for an annotation, *Deselect*. The 3D render's *Open GraphApp* is now **Open in GraphApp**: GraphApp with that cell alone; cells can be shown again from the list while there, and 3D render gives back the visibility from before. The GraphApp button keeps what is shown. An isolation under way is kept with the session.
- New: `graphapp.js` (pure: the palette, `unfinishedIds` as `Structure.unfinished`, `segmentPositions`, the settings, `findId`, `isolate`, `restoreVisibility`), `Renderer3D` `setLook`, `setGraphCell`, `setGraphSettings`, `seesAnything` and picking over GraphApp's dots, `_ringMesh` (the rings' builder, now shared), `GET /api/neurons/{source}/{id}/synapse-points` (`SbfsemService.synapse_points`, `SynapsePointDTO`), `api.synapsePoints`; one synapse is its own candidate in the right-click menu (`contextmenu.js`). Docs: `docs/user-guide.md` (GraphApp), `docs/api.md`, `docs/backend.md`, `DEVIATIONS.md` 5.16 (what differs from MATLAB's GraphApp and what is not ported). Tests: `tests/js/test_graphapp.mjs` (new, 6), `tests/js/test_contextmenu.mjs` (+1), `tests/unit/test_synapse_points.py` (new, 2: one point a synapse, where the 3D render's markers are; none for a cell without, a 404 for one not loaded). `tools/check_app.py --only graphapp` (new, 22 with real clicks on c943 and c21768: drawn in the background, the switch with the camera kept, black, the controls, the list's colors and sections, a synapse's readout and its partner, Find ID by synapse ID, Isolate and back, Open in GraphApp and back with a cell shown again from the list, under 50 ms a switch); `tools/check_renderer.py` 70/70 and the app's `waiting`, `draws`, `undo`, `blind`, `hold`, `orbit`, `conflicts`, `strata` and `notice` pass with the renderer's two layers (`orbit` and `conflicts` on a second run: Chrome dropped its connection mid-run the first time). `tools/check_contextmenu.py` fails the same 9 checks of its `thin`, `layers` and `gesture` sections on this dev server with the 2.26.0 and 2.27.0 front ends as with this one, so they are not this release's; its `compare` check now looks for *Open in GraphApp*.

## 2.27.0 — 2026-10-21

### The Stratification chart: gridlines every 20 %, a box to set them, and the chart as a PDF and its data as Excel (2026-10-21)

- **The depth axis' gridlines and labels run every 20 % by default** (INL, 20, 40, 60, 80, GCL; they were every 25 %), as asked in #ai-requests on 2026-10-21, and the user's decision the same day for everyone.
- **Ticks every … %**, beside Bins, sets the step: anything from 1 to 100, kept in this browser. A step that does not divide 100 ends with a shorter interval (30: INL, 30, 60, 90, GCL); when lines crowd (under 26 px apart on screen, 20 pt in the PDF) only every k-th is labeled, and never one crowding the GCL. It redraws the chart without asking the server again (`charts.js` `iplTicks`, `labeledTicks`; the PDF uses the same rule, `ipl_ticks`, `labeled_ticks`).
- **PDF…** asks, before it makes the file, whether to add the data on the pages after the chart: the statistics and each cell's binned counts, and every annotation's depth cell by cell, each with its page estimate (the last choice kept in this browser). Page 1 is the chart as vectors (matplotlib's PDF backend, the text kept as text), on a page the size of the figure, 8 × 4.6 in, with one line under it: bins, soma, outliers, gridlines, version and time. Every annotation's depth stops at 20,000 rows (about 360 pages): on this Mac 1,567 rows took 5.3 s (28 pages) in the web service's one process; past it the dialog and the server point to the workbook. Chart alone: 0.16 s, 16 kB.
- **Data .xlsx**: a Summary sheet with a column pair per cell (each bin's center in percent and its count, by bin number, since each cell's bins span its own depths), the statistics in percent and the settings; and a sheet per cell with every annotation's Location ID, section, X/Y/Z, radius, IPL depth (%) and whether the chart counts it or why not (soma, outside surfaces, outlier). Inferior c21768: 104 kB.
- New: `sbfsem.analysis.stratification.annotation_depths` (its counted depths are `ipl_depth`'s, in order, under every setting), `sbfsem.export.stratification` (`stratification_pdf`, `stratification_xlsx`, `ipl_ticks`, `labeled_ticks`, `PDF_MAX_ANNOTATION_ROWS`), `SbfsemService.stratification_tables`, `POST /api/stratification/export.pdf` and `export.xlsx` (the copies the page names; every cell's volume checked before any cell is read), `api.stratificationExport`, the PDF dialog and the boxes in `index.html`, Settings' *Stratification chart* item. Docs: `docs/user-guide.md` (Stratification), `docs/api.md`, `docs/backend.md`. Tests: `tests/unit/test_stratification.py` (+5: each annotation's depth against `ipl_depth` under the four settings, and outside the surfaces), `tests/unit/test_stratification_export.py` (new, 5: the gridline rule and its thinning, the workbook's sheets and numbers, the PDF's pages as vectors with no picture and no attribution in its metadata, the routes, their refusals and the row limit), `tests/js/test_charts.mjs` (+2), `tests/unit/test_viking.py` (+1: an export naming a volume the account may not open is a 403 in every spelling of JSON, with a granted cell beside it or in the query string, and no cell is read; the two routes listed as checking their own volumes). `tools/check_app.py --only strataexport` (new, 9: 20 % by default, 10 % redrawn without a request, the workbook, the dialog's defaults and estimate, the PDF of the chart alone, the choice kept, the step kept across a reload); `--only strata` passes with it.

## 2.26.1 — 2026-10-21

### A cell built into a view that shows nothing is framed, and `m` works without a click in the render (2026-10-21)

- **A surface that lands in a view showing no cell now frames it**, as Reset view would (the user's choice of 2026-10-21, from the second half of the c162392 report in #ai-requests: the cell built, but the view stayed blank until a tab switch or Reset view, and five minutes of waiting changed nothing). Only a load into an empty list used to frame (`loadCells`' `first`); a load into a list that already held a row (the cell's own failed row, or a session brought back) left the camera at a fresh page's spot by the origin, nowhere near a Viking volume's cells, and so did a fix applied after a failed first build. The rule is the renderer's new `seesAnything()`: whether any shown surface, skeleton, ring set, line or point cloud has its box inside the view frustum (null when the view has no size, a hidden tab). A view that shows any part of a cell is never moved, nor one Held in Display, and a restore keeps its own logic, then frames a restored view that looks at none of its cells. Hold's hover help says it now covers both framings.
- **`m` resets the view wherever the focus is**, not only after a click in the render: the canvas took its keys only with the focus on it, and after pressing Load the focus is on Load. Not from a text box, a dropdown (which takes letters to pick an entry), a dialog or with a modifier; the canvas still takes its own keys.
- Docs: `docs/user-guide.md` (the load strip's framing, Hold, the key table). `tools/check_app.py --only blind` (new, 8 with a real key: a first load frames; a view turned away shows nothing; a load into a list with a row frames it; a view that shows a cell is not moved; Hold keeps even a view that shows nothing; `m` with the focus on Load; `m` typed into the ID box is a letter). 2 of the 8 fail on 2.26.0's `app.js` (the load into a list with a row, and `m` on Load). `--only hold,orbit,waiting` pass with it (28 in all). Checked in the browser: RC1 c62511 failed under expert render mode with the camera turned away, then the Closed curve fix applied: framed on its own, no console errors.

## 2.26.0 — 2026-10-21

### A render that fails is built again with settings that draw the cell, unless expert render mode is on; a load asks Viking first (2026-10-21)

- **A cell's render that fails because of its settings is now built again with settings that work, and the cell keeps the first that draws it** (the user's decision of 2026-10-21: on for everyone by default, sticking to the cell; a report in #ai-requests that day, Temporal Monkey c162392: *Render failed … the build produced an empty mesh*). The order: what mends that failure in the same technique (the Voxel size the server says fits; twice as coarse, or the default Fine voxel and Face cap, after running out of memory; 0.05 µm when an outline method built nothing), the technique's defaults (yours if saved), Voxel remesh, Hybrid for a cell with traced outlines, then Closed curve at 0.25 µm and at 0.05 µm, which draws every annotation, linked or not, as its own disc or outline in its section. A notice names what the cell is drawn with and why, with **Build as I set it**; the cell's row shows `auto`; the cell keeps the settings until its annotations change in Viking, when it is built as asked again. Only a failure of the settings is answered this way: the network, a restart or a lost job are said as before. Render compare builds its panes as set.
- **Expert render mode** (Settings → *Rendering*, a checkbox, kept in this browser; its hover says both settings): render settings are built verbatim, even when a cell cannot be built with them, and nothing falls back (not the outline raster's Voxel size either, which was always fitted before). The render panel now marks the settings to change for a failed build **under every technique**, not only the Closed curve and Fine voxel cases it marked since 2.18.0: **Method** and **Pathway** for a build that came back empty or broke, **Voxel** for an outline raster refused or out of memory, **Fine voxel** and **Face cap** for a whole-cell field out of memory, black with red text, with the same ladder as its ways to fix it, best first. The banner says which: the panel marks them, the app tried every fix and none drew the cell (*no technique could build a surface from c62511 (1 annotation, no links); load it again (↻) once more of it is traced*), or the failure was not the settings'.
- **Measured before building it.** Production's job log, 2026-10-16 to 10-21: 1,094 builds, 31 showed nothing: 11 empty (all cells with 1 annotation: c162392 ×6, c162362 ×4, c162398), 17 Closed curve builds over the voxel or face limit, 3 build processes killed; since 10-01, 29 of 31 empty builds were cells with 1 to 5 annotations. Through the service on the test fixtures: one disc, or three unlinked, built 0 faces under every disc technique (Voxel remesh, Voxel remesh orig, Original, Tube, Convolution, Wrap); Closed curve drew a lone disc of radius 0.85 µm at 0.25 µm (172 faces) and one of 0.26 µm only finer; three traced outlines in one plane drew under every technique but Convolution. So the disc techniques are skipped for a disc technique on a cell with no links, and the ladder ends at Closed curve. On a dev server, RC1 c62511 (1 annotation) under Voxel remesh orig: empty, Closed curve 0.25 µm empty, Closed curve 0.05 µm drawn, in about a second.
- **A load asks Viking first.** The empty render of c162392 was not its settings: the server held a copy loaded at 15:58 UTC, when the cell had 1 annotation, and answered the next load, at 17:20, from it, when it had 153 (the page's freshness check marked it a second later; a refresh at 17:22 built it). A copy held, or read from the disk cache (which never expires), is now checked against Viking first, one `StructureFreshnessBatch` request for the cell's own annotations (about 30 ms from the server, 170 to 300 ms for a volume's first), at most every 30 s per copy, and fetched again past the cache when Viking has a newer edit or another count. `refresh` skips the check, an offline service never asks, and a question Viking does not answer leaves the copy as it is.
- New: `renderfallback.js` (pure: `failureOf`, `fallbacks`, `failureKeys`, `failureHeadline`, `makeupText`, `exhaustedNote`, `FINEST_PIXEL` moved here from `app.js`), `renderConflicts(…, { expert })` with failed builds as entries (`failure`, `summary`), `settings.js` `expertRender` / `setExpertRender` / `EXPERT_RENDER_HELP` and the *Rendering* card, `app.js` `fallBack`, `noteFellBack`, `buildAsSet`, `isExpert` and `addToScene`'s `obtain`, the record's `fallback` and `renderFailure`, the notice's action button; `SbfsemService._viking_newer`, `FRESH_CHECK_S`, `Neuron.fresh_checked_at`. Docs: `docs/user-guide.md` (*When a render fails*, *Cells edited in Viking*, Settings), `docs/api.md` (`POST /api/neurons`), `docs/backend.md`. Tests: `tests/js/test_renderfallback.mjs` (new, 13), `tests/js/test_renderconflicts.mjs` (+6: every technique marked after a failed build, the fixes, the notes by mode), `tests/js/test_state.mjs` (+1: the fallback kept until the annotations change), `tests/js/test_settings.mjs` (+1), `tests/unit/test_freshness.py` (+2: a held or cached copy older than Viking's fetched again, asked once per 30 s, not when refreshing, kept when Viking does not answer; an offline service never asks; 1 of the 2 fails on 2.25.0, the other is a guard). `tools/check_app.py` `notice`, `waiting`, `draws`, `undo`, `voxel`, `race`, `fine`, `conflicts` and `settings`: 68 passed (the build-stamp check run again on a freshly started server). Checked in the browser on c62511: the fallback, its notice, *Build as I set it*, the marks in both modes, a fix applied.

## 2.25.0 — 2026-10-20

### What a registration does to what each section image shows, in numbers (2026-10-20)

- **Two measures that do not reward smoothing for its own sake**, so the registrations can be ranked (the user, 2026-10-20: "I don't quantitatively know which is the best"). The link steps say how smoothly a cell runs from section to section, and the curve fit lowers them by construction. Annotations on one section were drawn on one image, so their offsets from each other, and from the synapses drawn on the same image, are what that image shows. A registration that moves sections as a whole keeps them; one that moves each annotation on its own does not. **Pairs**: two of the cell's own annotations on one section within 5 µm of each other (at their stored positions); how much the registration changed the offset between them. **Synapses**: each synapse against the cell's nearest annotation on its section within 5 µm; how much their offset changed (the curve fit moves the cell and leaves its synapses where they were drawn: on Inferior c1178 2,178 of its 2,436 annotations and 2 of its 385 synapses). Both are in the report's registrations page, under a new table "What each image shows, kept or changed", and in a new endpoint, `GET /api/neurons/{source}/{id}/registration-quality` (for the copy `?copy=` names), with the moves, the link steps, the coherent sections and the curve fit's pulls.
- **`tools/registration_quality.py`** runs every registration of many cells through a server and prints the numbers per cell and their medians over the cells; it unloads again only the copies it loaded. On three Inferior Monkey cells (c1178, c21768, c943; a dev server, 2026-10-20): the transforms changed nothing (the stored positions match them since Update Volume Positions in September). The Residual field lowered the median link step from 0.237, 0.194 and 0.345 µm to 0.190, 0.121 and 0.193 and left the images as drawn (pairs p95 at most 0.004 µm, no synapse moved off by 0.25 µm). The Curve fit gave 0.183, 0.124 and 0.209, and Field + fit 0.172, 0.110 and 0.159, with fewer jumps over 1.5 µm (per thousand links: Residual field 46.0, 12.7 and 10.6; Field + fit 32.0, 8.9 and 5.3). Both changed the offset of 24 to 35 % of the pairs by more than 0.25 µm (p95 0.46 to 0.83 µm) and moved the cell off 9 to 33 % of its synapses by more than 0.25 µm.
- New: `sbfsem.analysis.registration_quality` (`section_distortion`, `synapse_drift`, `offset_stats`), `sbfsem.service.facade.registration_quality`, `SbfsemService.registration_quality`, `RegistrationQualityDTO`, `OffsetChangeDTO`. Docs: `docs/api.md`, `docs/backend.md`, `docs/user-guide.md` (the report). Tests: `tests/unit/test_registration_quality.py` (new, 6: a section moved as a whole keeps what its image shows; a move per annotation changes the offsets and leaves the synapse behind; pairs found at the stored positions, a person's own moves not counted; moves that do not apply count nothing; the statistics; the route for the copy it names), `tests/unit/test_compare_report.py` (the registrations page's new table).

## 2.24.0 — 2026-10-20

### Render compare across registrations, and the report with them (2026-10-20)

- **The same rendering of a cell under several registrations, side by side** (the user's request of 2026-10-20: "compare the exact same cell with the exact same render parameters while changing multiple combinations of Registration", and the same in the PDF report). A Render compare layer has a **Registration** in its editor: As loaded (the cell as the 3D render has it, the default) or any of the eight: the stored positions or the current section transforms, each with no correction, Residual field, Curve fit or Field + fit (four where the volume's transforms are not read here). **Registrations…** in the toolbar copies the layer being edited once per registration ticked in a grid of the corrections by the positions, into one pane each (up to six) or as the layers of one pane (up to four); it starts with six ticked, and Set up and compare builds them; the choice is kept in this browser, and the Settings tab lists it among the stored items. Each registration is its own copy of the cell, without the person's moves, loaded on the server the first time a layer asks for it and kept beside the page's own (the server already held up to eight plain copies of a cell, `copy_tag` `<correction>.<0|1>`). Each layer is built from and measured against its own copy: its error map, the pane's annotations overlay and Position shift arrows (its first layer's copy), and a Difference across two panes on different registrations (`copy` and `copy_b`, which the server had since 2026-10-16 and no layer used). A chip names its registration first (`current+field+fit · Voxel remesh`), so six panes of one technique stay told apart when the chips are cut short. A copy whose correction the service did not apply is drawn without it, and the status line and the chip say so. On Inferior c1178 the six default registrations of the Original built in 13 s together on a dev server.
- **The report holds each rendering to its own registration.** A rendering carries its copy (`copy_tag`) and its registration in words; the server builds and measures each on its own copy, holds a pair across two to each its own, and puts every copy's serial in the job's key (a copy it does not hold is a 404). With two or more registrations the summary gains **"Summary: the registrations"**: what each moved of the cell's own annotations (by the transforms and by the correction: how many, median, 95th percentile, largest), how far each link steps sideways between its two sections at its positions (median, p90, p99, largest, how many over 1.5 µm), the sections whose annotations moved as one, and the curve fit's pulls toward an annotation at least 4× as wide, with a note that the fit lowers the steps by construction. The cover lists the registrations, the rendering and error-map pages name theirs, a pair across two names both, and its section cut draws B's annotations dashed where B's registration puts them. A new quick pick, **Across registrations**, ticks the pairs of one technique with the same settings on two registrations. On c1178 (Original, six registrations, two error maps, five pairs) the report took 78 s and made 37 pages, as the dialog said; the link steps' median was 0.237 µm at the stored positions and under the transforms alone, 0.190 with the Residual field, 0.183 with Curve fit and 0.172 with Field + fit (over 1.5 µm: 120, 120, 112, 79, 78).
- New: `registrations.js` (the vocabulary, the choices, the sweep's plan; pure), `registrationdialog.js`, `api.loadCopy` (a copy loaded without becoming the tab's), `api.nodes` / `api.closedCurves` with a `copy`, `CompareView.setLayerRegistration`, `sweepRegistrations` and `sweepContext`, `comparelayers.meshKey` with the copy, `comparereport.copiesOf` and the `registration` pick; on the server `ReportRenderingBody.copy_tag` and `registration`, `_report_copies`, `ReportRendering.copy` / `registration`, `ReportSpec.copies`, the `summary-registrations` page, and `_ReportSource`'s per-rendering copies, `annotations_of`, `annotation_names_of` and `registration_facts`. Docs: `docs/user-guide.md` (Registrations: one cell under several; the report), `docs/api.md`, `docs/backend.md`. Tests: `tests/js/test_registrations.mjs` (new, 5), `tests/js/test_compare.mjs` (+7: a layer's copy loaded once and built by its tag; out of date and back; its error map and a pane's rings of its copy; a Difference across two copies; a correction not applied, said; the sweep into panes and layers; the report's copies), `tests/js/test_apicopy.mjs` (+1), `tests/js/test_comparereport.mjs` (+1), `tests/unit/test_compare_report.py` (+2: a report across two registrations has their page and holds each to its own annotations; through the web job, each rendering built and measured on its own copy, the pair across them with `copy_b`, an unheld copy a 404). `tools/check_app.py --only registrations` (new, 10 with the real dialog on c1178: the grid, the refusal of six layers, a 480 px window in both themes, the builds by copy, an error map of its own copy, the report dialog's rows and pick); `--only comparereport` 18/18.

## 2.23.1 — 2026-10-20

### The render no longer scrolls sideways on a narrow window when an annotation is selected (2026-10-20)

- **With an annotation selected, the 3D render's readout and marker table ran past the right edge of a narrow window, and the whole page scrolled sideways**: 106 px at a 480 px window and 124 px at 768 px (Inferior Monkey c1178, Location 1328721), in both themes, in 2.23.0 and before. Where the mouse-and-keys line has folded into its **?**, the readout column kept the floor it needs beside that line, the width of its widest part, and the marker table, 538 px of unbreakable numbers, was its widest part; the column was 538 px in the 280 px left beside the **?** and the view cube. Folded, the column now takes that width and no more. A field too long for it goes onto two lines at its natural break, the cell and then its µm, the Location ID and then its volume (each written as two groups, `writeGroups` in `app.js`), and breaks inside a group only if that alone is too wide. The marker table scrolls sideways in its own box, and the move panel's two lines of numbers wrap in theirs (its position line ran 16 px past the panel at 480 px once the column fit). Unfolded, nothing changes: at 1440 px the readout, table and hint have the same boxes as before (readout 545 × 64 px, table 538 × 46 px, hint from 875 to 1288 px).
- Tests: `tools/check_app.py --only narrow` (new, 7 on c1178 1328721: the wide readout at 1440 px, no sideways scroll at 480 and 768 px in light and dark with the table scrolling in its box, the two fields' groups on lines of their own at 480 px, and the move panel inside the column). It fails 7 of 7 on 2.23.0 (page 106 px; move panel to x = 482). `--only locate` (6, now sharing `typed` with it) and `tools/check_contextmenu.py --only markers` (15) pass with it. Docs: `docs/user-guide.md` (the folded readout).

## 2.23.0 — 2026-10-20

### A cell's own panel says which annotations the curve fit pulled toward a soma (2026-10-20)

- **The Position shift section of a cell under Curve fit or Field + fit lists the annotations the Correction log flags for it**, so nobody has to open Settings to see them (the user's choice of 2026-10-20: the line, clickable IDs and a count on the shut section). It reads *Curve fit pulled 3 annotations toward one 4× as wide or wider:* followed by their Location IDs, whether the arrows are on or not; a Location ID selects the annotation in the 3D view, drawn yellow, and its hover says how far it moved, toward which annotation, how far along the way and what moved with it. The shut section counts them (`off · 3 pulled`). The ratio is the Settings tab's *Wider by at least*, kept in this browser (default 4×): changing it there changes what every cell panel lists at once. Nothing is shown for a cell with none, under no correction or under the residual field alone, and only an expanded cell's panel asks the server, once per copy, annotations and ratio. Inferior Monkey c1178 under Field + fit: 1328721, 2028495 and 690259 at 4×, none at 20×.
- New: `GET /api/neurons/{source}/{id}/correction-pulls?ratio=` (the cell's own rows of `GET /api/correction-log`, for the copy named by `?copy=`; `off` and not checked without a correction; a copy with manual moves answers with its base copy's pulls), `SbfsemService.correction_pulls` (the log and it share `_correction_cell`), `CorrectionPullsDTO`, `api.correctionPulls`, `ShiftController.pullsFor`, `shiftpanel.pullsRow`, and in `settings.js` `savedRatio`, `pullTitle`, `cellPullsView` and the box's `onRatioChange`. Docs: `docs/user-guide.md` (Position shift, Correction log), `docs/api.md`, `docs/backend.md`. Tests: `tests/unit/test_correction_checks.py` (+2: a cell's pulls for the copy and ratio asked, the same rows as the log's, its ratio limits and a 404; a cell without a correction is `off`, a moved copy answers its base's), `tests/js/test_settings.mjs` (+3), `tests/js/test_shiftlayer.mjs` (+4: asked once per copy, annotations and ratio and only of a curve-fit cell, a failed ask not repeated, a late answer for an old ratio dropped, the summary's count). `tools/check_app.py --only shiftpulls` (new, 7 with real clicks on c1178: the shut count with the layer off, the line and its IDs, a Location ID selected yellow, the Settings ratio at 20× and back, the row inside the panel at 480 px); `--only correctionlog` (8) and `tools/check_shifts.py --only panel` (7) pass with it.

## 2.22.1 — 2026-10-20

### The Correction log leaves out annotations that moved past the wider one (2026-10-20)

- **A row is now listed only when the move does not carry the annotation past the wider annotation** (*Of the way* at most 1; the user's choice of four rules, measured first). On production at 4× (19 cells), 2.22.0 listed 64 rows; 59 remain. The five left out were not the soma's pull: RC2 c74420's 773079, 774261 and 774992 and RPC1 c430's 197239 are tips (one link, r 0.02 to 0.08 µm) beside a thin neighbor (r 0.09 to 0.33 µm, 4 to 6× only because the tip is so thin) under 0.7 µm away, moved 1.00 to 1.06 µm, just over the 1 µm floor (197239 with its neighbor, which was pulled 0.44 of the way to an annotation two links off, 3.4× its width); RPC2 c787's 142616 is a point of r 0.001 µm drawn inside an outline, placed 3/4 of the way to its other, thin neighbor, its direction to the outline 0.37 µm away a coincidence. Rows kept at 2×, 3×, 4× and 6×: 118, 84, 64 and 40 before; 107, 76, 59 and 39 now. Bounding *Of the way* to 0.2 to 0.8 would also have dropped RC2 c5106's 535854 (0.93), and a band around 0.5 13 or 22 rows that are this bug.
- **What *Of the way* measures, measured.** The fit puts an annotation with two links on the line between its neighbors' centroids, as far along it as its section is between theirs: 45 flagged rows in six cells loaded under Curve fit sat within 0.08 µm of that point (0.1 to 0.4 µm on RC2). So it is about 0.5 when the neighbors are a section either side and a third, two thirds or three quarters when they are not: RC1 c410's 1567770 went 0.31 of the way to a soma two sections away, and c410's 360982 0.75. The Settings card, the user guide, `docs/api.md` and `docs/backend.md` now say so in place of "about 0.5 is this bug".
- Inferior Monkey c1178 lists what it listed at every ratio from 2× up; at 1× to 1.35× under Field + fit it no longer lists 1720976, which moved onto its neighbor and the field's part 1.4 % past it (under Curve fit alone it lands on it, 0.99998 of the way, and stays). New: `correction_checks.MAX_FRAC`. Tests: `tests/unit/test_correction_checks.py` (+3: a tip moved past its thin neighbor, a pull a third of the way to a soma two sections away, a move onto the wider one and one past it; two changed: the links test now finds no pull, c1178 under Field + fit leaves out 1720976); 4 of the 5 fail on 2.22.0's rule (the third of the way is a guard and passes on both).

## 2.22.0 — 2026-10-20

### The Correction log: annotations Viking's curve fit pulled toward a soma, in Settings (2026-10-20)

- **The Settings tab has a Correction log** (asked for 2026-10-20: a way to see when Viking's section correction pulls a process toward a soma, "maybe in a log under Settings", with a box for the ratio). Viking's `CorrectStructures` curve fit (service 1.2.0) takes a soma's or a large outline's centroid as a control point, so a thin process leaving a soma is moved about halfway to the soma's center; [Viking-Server] confirmed it, and their fix (leaving out a neighbor more than 4× the node's XY extent) is not deployed yet. The log lists, for every cell loaded on the server under Curve fit or Field + fit that the viewer may see, each annotation the correction moved toward its widest linked annotation when that one is at least the ratio as wide, the move points at it (cosine over 0.8) and is longer than its diameter (and 1 µm): the volume, cell, mode, service version, Location ID, section, radius, move, the wider annotation and its radius, the ratio, how far along the line between them it went (about 0.5 is this bug) and the chain neighbors that moved with it, which the one-link test cannot see. A Location ID selects the annotation in the 3D view, drawn yellow (a cell this tab has not loaded goes to the Structure ID box with its volume); ↗ shows it in Viking. *Wider by at least* sets the ratio (default 4×, the extent ratio Viking's fix uses, kept in the browser); it is labeled as setting the log only, since the service takes no such setting yet; `CorrectStructuresRequest` field 6 and `_structures_key` are marked for it once Viking assigns the field.
- **Measured on production data** (Inferior Monkey c1178, live registration, service 1.2.0). Curve fit at 4×: 1328721 (section 1160, r 0.737 µm) moved 10.645 µm toward 1557441 (r 9.887 µm, 13×), 0.495 of the way, and the tip 1328723 with it (10.86 µm, its own neighbor thin); 2028495 (section 1180, r 2.477 µm) 10.356 µm toward 2028493 (r 10.786, 4.4×), 0.497 of the way. Field + fit adds 690259 (section 1114, r 0.253 µm), 1.127 µm toward 40440 (6.7×), 0.43. Moved annotations next to a wider one, and how many were pulled, under Curve fit: 2× 55 and 3, 3× 17 and 2, 4× 12 and 2, 6× 6 and 1. 39961 (r 2.618 µm) moved 4.0 µm toward 39973 (2.04×, 0.49 of the way), less than its diameter, so it is not listed at any ratio. The check takes 3 ms on c1178, at every load with a fit; the server's log names the pulls at 4×.
- The cell's correction status now carries the corrections service's `service_version` (the stamp its cached answer is keyed on). New: `sbfsem.analysis.correction_checks` (`scan`, `scan_neuron`, `PullScan.at`, `n_next_to_wider`), `SbfsemService.correction_log`, `GET /api/correction-log?ratio=`, `api.correctionLog`, the card in `settings.js` (its rules pure: `parseRatio`, `formatRatio`, `correctionLogView`). Docs: `docs/user-guide.md`, `docs/api.md`, `docs/backend.md`. Tests: `tests/unit/test_correction_checks.py` (new, 11: a synthetic soma and process checked by hand; c1178's production moves pinned from a 75 kB fixture, both modes and the counts at four ratios; the endpoint and its ratio limits; a moved copy left to its base), `tests/unit/test_corrections.py` (+2: a Field + fit load through the service logs and lists a pull with what moved with it; the service version kept, cached too), `tests/unit/test_viking.py` (+1: the log lists only the volumes a Viking user may open), `tests/js/test_settings.mjs` (+4). `tools/check_app.py --only correctionlog` (new, 7 with real clicks on c1178: the rows, the ratio box, a refused ratio, a Location ID selected yellow, Show in Viking, the table scrolling in its card at 480 px); `--only settings` (7) passes with the new card.

## 2.21.0 — 2026-10-20

### A comparison report from Render compare, as a color PDF (2026-10-20)

- **Render compare has a Report… button** (asked for 2026-10-20: "create a button to export the data … each render type will be compared … a table showing the quantitative error between render types … a color PDF where we can select each comparison that goes into it"). It opens a dialog over the panes as they are: every built layer is a *rendering* (its technique with all of its settings, as built), listed with what sets it apart from the others of its technique ("Face cap 100,000") and its triangles, each with a box to hold it to the annotations. The pairs are a matrix of boxes, one per pair of the chosen renderings, with quick picks (All, None, Same technique, Across techniques, Panes, Within panes, Differences on screen); up to 15 pairs all start ticked. Then the viewpoints (This view, the panes' camera; XY1, XZ1, YZ1), the sign rule (exact by enclosure, or the normal's four times faster), a picture of each pane and the addendum on or off, and Letter or A4. The dialog says how many pages it will make and about how long the server will take; Create PDF makes it as a server job and saves it. Stop ends it, and the server stops at its next step; closed, the dialog lets it go on, the status line follows it and the PDF is saved when it is done.
- **Every chosen pair is measured both ways, whether or not a Difference pane shows it**, by the same functions the panes use (`mesh_difference(..., both=True)` by the chosen sign, and each rendering's error map), from the same caches, so what the panes already measured is free and what the report measures is there for them after.
- **What is in it**, with a bookmark and a link to every part: a cover with the cell, its volume, its copy, when, the renderings and a picture of every pane as it was on screen; a **summary** (the renderings' size, shape and error against the annotations; four matrices of the pairwise error, each cell a link to its pair: the symmetric mean distance, the Hausdorff distance, and row against column the mean signed distance and the 95th percentile; every pair ranked, most different first; charts of the error against the annotations and of volume, area, triangles and creases); then **a section per pane**: its picture and layers, for each rendering a page of its settings (every option its technique uses, the changed ones in blue, the ignored ones in gray) and shape, and a page against the annotations (pictures colored by the distance to the nearest annotation on one scale for the whole report, the distribution, the error along Z, the rims inside and outside, the worst places by Location ID and section), and three pages for each pair it leads: both surfaces colored by their signed distance to each other and where their outlines differ, from each viewpoint; every number both ways with its distributions and profiles along Z; and where they differ most, as section cuts with both outlines over the section's annotations, close-ups and the places by X, Y, Z and section. Last, **an addendum of nine pages**: each number's definition with the formula the code computes and a figure of what it measures, the volume between two surfaces from their distances with an example computed as the report is made.
- **Measured.** Inferior c943 from the page, three renderings, three pairs, three viewpoints, panes' pictures and the addendum: 35 pages, 1.1 MB, 31 s, exactly the pages the dialog said. Inferior c1178 (Voxel remesh 400,000 triangles, Original 194,200, Tube 77,452; three pairs both ways by enclosure; three viewpoints): 79 s, 34 pages, 1.05 MB, the process's peak 503 MB above its resident size with the surfaces already built (the gate weighs a report as its heaviest build or measurement plus 700 MB). The volume between two concentric spheres of 10 and 9.5 µm, from the distances, ½(∫_A d dA − ∫_B d dA): 597.5 against the exact 597.4 µm³, where either integral alone is 5 % off; on c943 Voxel remesh against the Original it reads +58 µm³ against the divergence volumes' +4.5, the Original's overlapping pieces (45 % of its surface hidden) counted more than once, which the pair page shows side by side.
- **New, server side**: `sbfsem.geometry.raster` (pictures without a GPU: an orthographic z-buffer in NumPy, exact coverage drawn at twice the size, the viewer's views and Flip Z; a sphere's drawn area is π r² to 0.01 %, 327,000 triangles in 0.37 s; `section_segments` for a cut), `sbfsem.analysis.compare_report` (a surface's facts, one direction of a difference over the surface's area, a pair both ways), `sbfsem.export.compare_pdf`, `compare_addendum` and `pdfpage` (the pages, drawn by matplotlib, put together by pypdf, the pictures stored as JPEG), `SbfsemService.compare_report`, `render_schema.describe_options` (a rendering's settings in the panel's words, against its technique's defaults). Routes: `POST /api/neurons/{source}/{id}/compare-report-job` and `GET /api/compare-reports/{job_id}`. A cancel now stops a running job of a kind that can stop between its steps (a report: `sbfsem.progress.check_stop`, `jobs.STOPPABLE_KINDS`); a running build or measurement runs to its end as before. A new dependency, `pypdf` (pure Python, BSD).
- **New, in the page**: `comparereport.js` (the renderings, the pairs, the quick picks, the request, the page count, which is the server's plan, and the time, pure) and `reportdialog.js`; `CompareView.reportSources`, `reportCamera` and `paneSnapshots`; `Renderer3D.snapshotURL`.
- Docs: `docs/user-guide.md` (The comparison report), `docs/api.md`, `docs/backend.md`. Tests: `tests/unit/test_compare_report.py` (new, 17: the rasterizer's coverage, depth and views, a cut; the numbers of concentric spheres and of area weighting; the settings in words; a PDF's pages, bookmarks, links and progress; a rendering that will not build; a stop between steps; the routes, the download, what they refuse, the pane pictures they take; a cancel stops a running report and not a running build), `tests/js/test_comparereport.mjs` (new, 9). `tools/check_app.py --only comparereport` (new, 19 with real clicks: the dialog, the picks, a PDF made and saved with the pages it said, the panes' pictures and camera in the request, Stop cancelled on the server, closed while it works); `--only comparetoolbar` (10) passes with the new button.

## 2.20.2 — 2026-10-20

### The cost chip prices a Hybrid in one field as the build gate does (2026-10-20)

- **A Hybrid under Voxel remesh or Ultraliser on a cell with traced outlines and discs is one surface (2.7.0), but the render estimate still priced the two halves it no longer builds:** the outline raster's build (450 MB and 290 bytes a triangle) plus the old price of the discs alone (420 MB and 0.3 MB a disc). The build is the discs' whole-cell sheet with the outlines drawn into it at the discs' voxel, and 2.19.3 made the build gate price it so; the page's estimate did not follow, and its memory check, which coarsens a cell that does not fit, passed whatever the discs alone allowed. Measured on this Mac, Hybrid voxel2 at the default Face cap, the build process and its decimator's child together at their highest (2.19.8 moved the decimator into a child, so `sbfsem-measure`'s own peak no longer counts it):

  | cell | Voxel size | measured | the page said | now (the gate's where it plans) |
  |---|---|---|---|---|
  | RPC1 c2628 (26 discs) | 0.25 µm | 2,849 MB | 989 | 3,293 |
  | | 0.1 µm | 4,269 | 1,235 | 4,762 |
  | | 0.05 µm | 4,751 | 1,798 | 5,149 |
  | Inferior c1178 (2,281) | 0.25 µm | 1,322 | 1,588 | 1,888 |
  | | 0.05 µm | 1,797 | 1,966 | 3,889 |
  | RC1 c410 (1,097) | 0.25 µm | 1,149 | 1,239 | 1,256 |
  | | 0.05 µm | 2,376 | 1,608 | 2,553 |
  | Inferior c16137 (1,833) | 0.25 µm | | 1,432 | 1,881 |

- **How:** the estimate makes the gate's own plan of the sheet at the size asked (`FieldPlanner.hybrid_sheet`), and the gate then finds it made: 0.2 to 6 s the first time a cell is asked at a size (c16137 at 0.25 µm to c2628 at 0.025), then nothing. It is made in the one slot the web process rasters in; while another raster holds it the page is told the old price, marked approximate, and asks again. Past the raster the web process may make (20 million voxels, 900,000 exposed faces: c2628 finer than about 0.1 µm) the gate prices the most any budget lets a build draw, 10 million raw triangles (9.2 to 14.4 GB for these cells, so the build runs alone). The page instead plans the finest size coarser that it may raster and carries that plan to the size asked (`HybridSheet.raw_at`: the field sized again as `plan_voxel` sizes it, the discs' own voxel no coarser than the size and the raw budget widened by the outline half's triangles there), with the outline raster's price held at a 20-million-voxel raster's: a one-field build keeps its raster through the field, not the outline half's own contour, which it makes and lets go first. Carried from a plan at 0.1 µm, the sheet comes out 7 to 15 % short of each size's own plan on c2628 (0.07 to 0.04 µm), 14 to 34 % on c410, whose field's work budget moves with the raster's footprint, and exact on c1178; with the raster's price on top every build measured stayed under its price (by 7 to 116 %). A one-field sheet is held to 10 million raw triangles, so no such build passes about 10 GB.
- **The triangles are the ones the build keeps:** its Face cap and the outline half's own, as every build measured kept them to the triangle (c2628 at 0.25 µm 712,411, where the page said 384,075). Serving, the page's text and the tab's heap follow from them.
- **An answer was kept by the size and the method's own options**, not by the Face cap, the Fine voxel or the other options that size a Hybrid's sheet: asked again at another Face cap, the page was told the first answer. They are in its key now.
- **Over a limit, the size that fits a one-field Hybrid is searched from the size asked up.** Where the outline half's triangles pass the sheet (c2628 at 0.025 µm) the sheet is no longer decimated and its price falls as the size shrinks, so a search from the finest end could offer a size finer than the one that did not fit.
- Not changed: the build gate's prices, and every other method and pathway. Seen and left as follow-ups: the gate adds the outline raster's own price (50 bytes a voxel) to the sheet, which no one-field build measured holds (c1178 at 0.05 µm peaked at 1,797 MB, and the gate would weigh it 3,999 if it planned it); and the estimate's seconds still count the outline half alone (c2628 at 0.25 µm: about 6 s on production, where this Mac took 15).
- Code: `unify.size_voxel` and `body_areas` (`_size_voxel` split, the same arithmetic: the geometry fingerprints pass), `estimate.HybridSheet`, `OneField`, `_FieldPrice`, `CostEstimator._field_price`, `SbfsemService._one_field_cost` and `_plan_options`; `estimate_peak_mb` takes the plan's numbers (`outline_voxels`, `hybrid_sheet`), so the page's price is the gate's own code. Tests: `tests/unit/test_estimate.py` (+5 on the offline c1178: the page is the gate's price and the build's triangles, the Face cap keys the answer, a size too fine to raster here is priced from a coarser plan and under the gate's most, over the memory it is never fitted finer, and a busy slot answers approximate; all 5 fail on 2.20.1). Docs: `docs/api.md` (`render-estimate`: `one_field`), `docs/user-guide.md` (the cost chip).

## 2.20.1 — 2026-10-20

### A fine Voxel remesh peaks lower again, and the default build decimates beside half as much (2026-10-20)

- **A render now hands what it has freed back to the system between its steps: once a whole-cell field is made (Voxel remesh, Convolution, Ultraliser, Hybrid in one field) and again between the smoothing and the decimating.** glibc keeps freed memory as heap unless it is asked to give it back (`malloc_trim`), and a field build frees much of it in small pieces: the blocks' triangles, let go once they are welded into the sheet, are about 180 MB of Inferior c1178 at 0.042 µm, and they stayed resident through the smoothing beside its own arrays. 2.19.8 already did this as a chunked decimation starts. Measured on the server, c1178, each build's peak counting the decimator's child, 2.20.0 → 2.20.1 (2.20.0 builds with 2.19.8's code), every surface the same to the bit (the same SHA-256):
  - at 0.042 µm under a Face cap of 3.4 million (6.9 million raw triangles), 952 to 958 → 907 to 913 MB in a fresh process and 957 → 904 for the same build made again. The smoothing step itself went 953–957 → 787–795. The build's peak is now the weld of the blocks, which is its live arrays.
  - the default build (842,000 raw triangles to 400,000), 571–572 → 513–514 MB in a fresh process and 595–600 → 513–516 made again. After the fine builds it went 755 → 524, and after an uncapped one 637 → 517. The build process holds about 230 MB while the decimator's child works, where it held 460.
  - uncapped (2.3 million triangles kept), 497 → 439 MB.
  - at 0.07 µm under 1.2 million (2.5 million raw), the peak is unchanged (607–616 against 611–628). It is set by the chunked decimation's child, which 2.19.8 already starts on a trimmed heap.
- Each trim takes 2 to 17 ms. Timed on the server with the old and new code taking turns: the fine build 86.2 and 86.4 → 81.8 and 84.0 s, the default 11.3 to 12.3 → 11.2 to 11.5 s, within the runs' spread.
- Trims inside the field step as well, before the weld and before the tied sheet is welded, were measured and not adopted. They hand back 4 to 66 MB and moved no build's peak (`docs/context/rejected-ideas.md`).
- No stored surface changes and nothing is built again (no `GEOMETRY_VERSION` bump). The build gate's prices are unchanged.
- Docs: `docs/deployment.md` (the build processes). Tests: `tests/unit/test_raw_sheet_memory.py` (+1: the trims fall once the field is contoured and tied and between the two stages, in either order, never with a collection, and the surface is the one built without them; it fails on 2.20.0, which makes neither).

## 2.20.0 — 2026-10-20

### The view cube in Render compare, turning every pane (2026-10-20)

- **Render compare has the 3D render's view cube in its top-right corner** (asked for 2026-10-20: "add this cube to the upper right corner of Render compare too. Sync with all windows"). It sits in whichever pane is there (the last of the top row: pane 1 of 1, 2 of 2 or 4, 3 of 3, 5 or 6), or in the pane that fills the grid, under its header, and shows the focused pane's camera. Double-clicking a face, an edge or a corner, the quarter-turn triangles and arrows, and a drag all turn **every pane**. With Sync cameras the focused pane turns and Sync carries the others along frame by frame. Without it each pane turns to the same direction about its own pivot, keeping its own zoom and pan, and a drag orbits each by the same amount. The house is Reset view: the focused pane's, followed by the rest, with Sync; every pane's own without it. The 3D render's **View cube** box shows or hides it here too. In the pane that holds it, the Position shift legend moves from the top right to the bottom right, where the 3D render has it (above a Difference pane's scale). Code: `CompareView.setViewCube` and the turning of the panes (`compare.js`); `ViewCube` now turns any view with the renderer's five members, and `attach` moves it between panes.
- **Sync cameras copied a camera without its orbit frame.** A pane given another pane's camera kept OrbitControls' frame for its old up vector, and its next update pushed a view straight down that old pole 1e-6 rad off it (the clamp OrbitControls keeps short of the pole), the rule the renderer follows everywhere else. `_copyCamera` re-syncs it now. And because the last step of a turn is too small for the controls to report as a change, Sync never copied the arrival itself (the other pane stopped 1.1e-6 rad short of an edge view): the cube copies it at the end.
- Tests: `tests/js/test_compare.mjs` (+3: the cube's pane for every count and a maximized pane, and the legend's room; with and without Sync, which panes turn and spin and the arrival copied; the house; Flip Z from the shown pane). `tools/check_app.py --only comparecube` (new, 11 with a real mouse, on c943 in two and three panes; the arrival under Sync failed before both fixes). Unchanged and passing: `--only viewcube,compare,comparekeys,comparestate` (54). Docs: `docs/user-guide.md` (View cube; Render compare).

## 2.19.8 — 2026-10-20

### A build no longer leaves the decimator's copy behind, and a fine capped Voxel remesh peaks lower (2026-10-20)

- **The quadric decimator now works in a process of its own, so what it copies of a surface goes when it ends.** `fast_simplification` keeps its copy of a mesh in global arrays that it clears but never shrinks, so a build process kept whatever they had grown to after the build, until it was retired for holding over 1,024 MB, and every later build in it peaked that much higher. Measured on the server, Inferior c1178, one process making several builds in turn, each build's peak counting the child, before → after: at 0.042 µm under a Face cap of 3.4 million (6.9 million raw triangles) the process holds 452 → 181 MB after the build (168 before it), and the same build made again peaks at 1,288 → 954 MB; a one-pass decimation of 2.1 million triangles (Face cap 1 million) raised what the process held from 453 to 760 MB, now 180, and the default build after it peaked at 933 → 638 MB. Each decimation of 200,000 triangles or more goes to a child started for it (0.23 s and 32 MB), which runs the same function of the same library; if the child cannot be started or dies, the decimation is done in the build process as before. Timed alone on the server, old and new code taking turns three times on the same sheets: 0.3 s more on the default build's 842,000 triangles (1.73 → 2.03 s), 0.2 s on the capped build's 6.9 million (17.9 → 18.2 s, within the runs' spread).
- **A chunked decimation lets the sheet go before its first chunk.** The chunks are taken out of the sheet first (24 bytes a raw triangle, against the sheet's 36), and what the process has freed is handed back to the system as the decimation starts and once the sheet is gone. c1178 at 0.042 µm under 3.4 million peaks at 1,092 → 950 MB in a fresh process: the decimating step 1,092 → 806, so the peak is now the smoothing's. At 0.07 µm under 1.2 million (2.5 million raw), 706 → 624 MB, and 861 → 611 for the same build made again. A chunk the decimator fails on is now kept as it was, with a warning, where the whole sheet used to be decimated in one pass instead: the sheet is no longer there.
- Every surface is the same to the bit: the same SHA-256 on the server for each build above, and on local sheets the old code against the new for chunks of several sizes, the last pass over the cuts and the one pass. No stored surface changes and nothing is built again (no `GEOMETRY_VERSION` bump). The build gate's prices are unchanged.
- Measured and turned down on the way (`docs/context/rejected-ideas.md`): a patched build of `fast_simplification` that frees its arrays; the child alone (the sheet still held beside it: 1,160 MB in a fresh process); the chunks taken out alone (no gain in a process that has built before: 1,291 MB); the chunks taken out while they are weighed (the peak moved there: 1,015 MB).
- Docs: `docs/deployment.md` (the build processes). Tests: `tests/unit/test_quadric_process.py` (new, 9): the child returns what the call in this process returns, byte for byte, for int32 and int64 triangles, with the border kept or not, several calls to one child; it ends with the decimation; a small mesh stays in this process unless the child already runs; `Mesh.decimate` is trimesh's `simplify_quadric_decimation` to the byte; chunks decimated in a child are those decimated here, the last pass over the cuts included; an error in the child is raised and the child answers on; a child that cannot start or dies leaves the call here; a chunk that fails is kept and the surface stays closed. `test_chunked_decimation.py`, `test_raw_sheet_memory.py` and `test_geometry_version.py` pass unchanged.

## 2.19.7 — 2026-10-20

### A finished error map or difference waits for the page as its text, at a sixth of the server's memory (2026-10-20)

- **A finished error map or mesh difference no longer holds a Python number per vertex on the server.** Render compare's measurements finish as jobs, and each job's result stayed in the web process for the ten minutes a finished job lingers. It was held as the model, every vertex's distance a Python number in a list (an error map has two per vertex: the distance and its gap along Z), and each poll wrote those lists out as JSON again. The result is now written once, when the measurement ends, as the JSON text its poll sends. The text is made straight from the measurement's arrays (`SbfsemService.deviation_buffers` and `diff_buffers`, `json_response.json_float_parts`), and the poll sends it as it is. Measured on production on the uncapped Voxel remesh of Inferior c1178 (7.07 million triangles, 3.54 million vertices), today's code (installed, its own process) against this one, after the same measurement:
  - the error map: making the result +362 MB at its peak → +222 MB (0.64 → 0.66 s); held while the job lingers 277 → 48 MB; the final poll +116 MB and 0.49 s → +49 MB and 0.02 s; the reply 50.3 MB either way;
  - a difference both ways against a second 7.07 M surface: making it +350 → +144 MB (0.93 → 0.68 s); held 269 → 27 MB; the poll +61 MB and 0.43 s → +28 MB and 0.01 s.
- **The page receives the same bytes**: the replies' SHA-256 are equal on both, and on real error maps and differences of c943 under four renderings and three ways of asking. Each number is written as pydantic writes it. A distance is rounded to 0.1 nm, so its shortest text is that decimal itself, and the writer checks this of every value. A list it cannot vouch for byte for byte is written by pydantic as before: a non-finite distance (sent as null), one off the 0.1 nm step, or one of 10¹¹ µm or more. The writer is faster than the lists were (0.07 s against 0.28 s for 3.54 M distances on this Mac).
- Nothing about the measurement changed: the error map of that surface still takes 11 to 13 minutes on one of the server's processors (661 to 761 s in these runs), the difference both ways 4 to 5 minutes.
- The blocking `mesh-deviation` and `mesh-diff` routes, which the viewer stopped using when the jobs replaced them (2.4.0; none in the server's log since 2026-10-15), still answer with the colored mesh as lists. Their bytes are unchanged.
- Docs: `docs/api.md`. Tests: `tests/unit/test_measure_jobs.py` (+6: real c943 error maps and differences under four renderings and three ways of asking give the model's bytes, every list written by the new writer; a finished error map and a difference both ways never make the model's lists, and their polls are the model's bytes; a list the writer cannot vouch for falls back to pydantic with the same bytes), `tests/unit/test_json_encoder.py` (+6: rounded lists at 1 to 4 decimals, by NumPy and by Python, signed, -0.0, either side of 10,000 and out to 10¹⁰, against pydantic's bytes; the same across chunks; what it refuses).


## 2.19.6 — 2026-10-20

### A finished render goes to the page from its arrays, at a tenth of the server's memory (2026-10-20)

- **Sending a finished surface to the page no longer grows the server by 400 bytes a triangle.** The mesh job turned the surface into a Python number per coordinate and index (the JSON's lists), then turned those back into the arrays of the binary the page collects. On production, c1178's uncapped Voxel remesh (7.07 million triangles) grew the web process by 2.7 GB for 10.6 s this way, and in the running service that, not the build, set the unit's peak (2,622 → 5,798 MB). The reply is now made straight from the surface's arrays (`SbfsemService.render_buffers`, `mesh_binary.encode_arrays`), and a client that asks for JSON has its lists made from the binary when it asks, as before. Measured on production from cached surfaces, the step alone (2.19.5's code against this, the same files): 1.70 M triangles +702 MB / 2.7 s → +97 MB / 0.5 s; 3.40 M +1,417 MB / 5.4 s → +146 MB / 1.0 s; 7.07 M +2,891 MB / 11.3 s → +263 MB / 2.0 s. In the running service the same uncapped c1178 build (7,072,272 triangles, a 71 s job through loopback under a copy of its own) now peaks the unit at 1,459 MB, the build's own peak; the web process went 640 → 1,150 MB taking the surface, encoding and sending it, and holds 1,028 MB after (the surface in the mesh cache and the 127 MB reply). Nothing in the build or the geometry changed, and both replies are the bytes they were (the same SHA-256 at all three sizes).
- **The surface's area and volume, in the same reply, are taken 16,384 triangles at a time**, so a surface's corners are no longer all held at once (509 MB for 7.07 M triangles, twice: once for the area, once for the volume); one gathering now serves both (`Mesh.area_and_volume`). Each triangle's number is computed by the same operations, so the sums are the same to the bit; 1.73 s → 1.27 s for 7.07 M on production.
- `vertex_data` (Color by strata) is rounded as Python's `round(v, 6)` rounds, bit for bit, at NumPy's speed (`facade.round_as_python`): `np.round` alone parts from it near halves (97,707 of 200,000 values made on a half), so those, the huge and the non-finite are rounded by Python itself.
- **The render estimate's cost of sending a surface follows** (Closed curve and Hybrid's cost chip, "sending it adds"): 65 MB and 28 bytes a triangle, 0.31 s a million on production, where it was 300 bytes and 3.5 s. RPC1 c2628 at 0.025 µm is now "≈ 9.6 M tri · 3.6 GB · 1 min 14 s" (6.1 GB and 1 min 44 s before). The build gate's prices are unchanged: the Voxel remesh field prices (`facade.FIELD_*`) still weigh builds 3 to 4 times their measured server peak, slack that until now also covered this step; whether to price them nearer the measured peak is a separate decision.
- The render route's JSON (`GET …/mesh`) and every other mesh in a reply (a difference, a deviation map, synapse markers, boundaries) are made through the same arrays, their lists by `tolist` rather than a number at a time, to the same bytes.
- Docs: `docs/api.md` (*A finished mesh as binary*, the estimate's `serve_mb`), `docs/user-guide.md` (the cost chip's example). Tests: `tests/unit/test_mesh_binary.py` (+15: nine real renders of c943, discs and Voxel remesh, cut along Z or by IPL depth, a cut that removes nothing, colored by depth, give the bytes of the old list path to the byte, binary and JSON; the cached surface is never changed and its faces are read-only; meshes the binary cannot carry stay the lists' JSON; `round_as_python` against Python's `round` on halves and their neighbors, exact ties, the huge, the tiny and the non-finite at 6, 4 and 0 digits; a render job never makes the lists), `tests/unit/test_meshops.py` (+4: area, volume and both at once by chunks of 1, 777, 16,384 and 262,144 triangles are the whole's to the bit).

## 2.19.5 — 2026-10-20

### A fine Voxel remesh takes a quarter to a third less memory, with the same surface (2026-10-20)

- **A Voxel remesh, Convolution or Ultraliser build at a fine voxel now peaks lower, and its surface is the same to the bit.** After 2.19.4 decimated a large sheet in chunks, the peak of such a build was the raw sheet's own processing, which held copies it did not need. Measured on the server, one build a process, with a profiler that samples the memory at each step of the build, before → after: Inferior c1178 at 0.042 µm under a Face cap of 3.4 million (6.9 million raw triangles), about 1,450 → 1,100 MB (two runs each: 1,445 and 1,448 → 1,095 and 1,104), 99 to 108 → 85 s; the same uncapped (Face cap 0, all 7 million kept), 1,413 → 954 MB, 76 → 69 s; at 0.07 µm under 1.2 million (2.5 million raw), 819 → 725 MB, 32 → 30 s. Every vertex and face comes out as the same bytes as in 2.19.4, so no stored surface changes and nothing is built again: checked on 29 builds of c943 and c1178 under every technique (Voxel remesh, Convolution, Ultraliser, Hybrid in one field and in two halves, Closed curve and the tube pathways), with and without ties, fillets, Exact tubes, Smooth surface, three smoothing passes and Decimate first, and on the server builds above.
- **Where it went, step by step** (c1178 at 0.042 µm under 3.4 million, the step's peak before → after):
  - The weld of the blocks' triangles, 1,081 → 686 MB. It stacked every block's vertices and faces, made float copies of the stack to find the vertices on block faces, two more copies of the faces while renumbering them, and turned the winding by copying the welded sheet twice. It now takes a run of blocks at a time and fills the sheet's arrays where they lie.
  - The tie step welded the sheet again with the untied sheet still alive, 1,338 → 690 MB: it now lets it go first. Its search for the gaps was handed a copy of every piece of the sheet, faces too, where it reads only their vertices, 1,042 → 811 MB; and counting the pieces after tying copied them all again just to count them, 1,180 → 908 MB. The pieces are now found from two sides of each triangle rather than three, which join its corners as well, and come out the same (scipy numbers them by their lowest vertex whatever the edges).
  - The Taubin smoothing, 1,414 → 945 MB. It gathered the whole edge list once per coordinate (24 bytes a triangle), and 2.19.4's own trim of its edge list kept a view that held the unsorted edges through the smoothing (another 24). It now sums a run of vertices at a time over the same neighbors in the same order and moves the vertices where they lie; Ultraliser's smoothing too. Building the neighbor lists takes one more sort (0.8 s, not 0.5, on 2.5 million triangles); the weld's runs more than make up for it.
  - The chunked decimator joined its chunks with the sheet still held by the pathway, 1,448 → 1,074 MB: the pathway now hands the sheet over and the decimator lets it go before the join.
- **What is left is the decimator's own.** `fast_simplification` keeps its triangles, vertices and references in global C++ arrays that it clears but never shrinks, so after a chunk of a million triangles about 300 MB stays with the process (in a build worker, until the worker is retired), and the decimating step peaks at about 1,100 MB on this build whatever the sheet's steps do. A fixed glibc mmap threshold (`MALLOC_MMAP_THRESHOLD_` of 1 MB, so freed arrays go back to the system at once) moved the peaks by 30 to 45 MB: not adopted (`docs/context/rejected-ideas.md`).
- The build gate's prices are unchanged, so they now stand further above the peaks they weigh.
- Tests: `tests/unit/test_raw_sheet_memory.py` (new, 9) holds each new step to the old code, kept in the test as the reference, byte for byte: the weld a run at a time at four run sizes and three block layouts (vertices, faces and each block's index, which the manual moves' smoothing reads), the winding turned in place, the neighbor sums by rows (a different term order changes 34 % of c1178's sums, so the test sees the order), Taubin's and Ultraliser's smoothing in place, the pieces and their count; and it checks that the chunked decimator lets a handed-over sheet go before it joins. `test_grid_reuse.py`, `test_geometry_version.py` and `test_chunked_decimation.py` pass unchanged; no `GEOMETRY_VERSION` bump.

## 2.19.4 — 2026-10-20

### A fine Voxel remesh under a large Face cap takes half the memory (2026-10-20)

- **A Voxel remesh, Convolution or Ultraliser build under a Face cap over a million now peaks at about half the memory it did, with the same surface.** Those are the caps that let the raw sheet past 3 million triangles, which is how a Fine voxel finer than the default is built. Decimating that sheet to the cap was the build's peak: `fast_simplification` copies the whole sheet into 160 bytes a triangle (and briefly two copies while its array grows). The sheet is now decimated a chunk of up to a million raw triangles at a time, cut along the block planes the fewest triangles cross, with the triangles along each cut locked so the chunks weld back exactly; each chunk's share of the cap follows the error its edges start with, so a flat soma still gives up more triangles than a thin arbor. Measured with `sbfsem-measure` on the server, before → after: Inferior c1178 at 0.042 µm under 3.4 million, 3,132 → 1,564 MB (100.7 → 102.2 s); c1178 at 0.07 µm under 1.2 million, 1,401 → 815 MB; c16137 at 0.04 µm under 1.2 million, 1,473 → 823 MB (30.6 → 32.7 s). Deviation from the annotations moved by at most 0.001 µm, creases by 0.0003, one visual body each. On this Mac c1178 at 0.04 µm under 3.4 million went from 5,615 to 3,135 MB (78 → 45 s), under 2 million from 3,842 to 2,249 MB, and at 0.045 µm under 5 million from 5,106 to 2,658 MB.
- **The build gate prices such a build accordingly**: the sheet as if every triangle were kept, plus 500 MB for a chunk, not 1,000 bytes a raw triangle (`FIELD_CHUNKED_DECIMATION_MB`, `field_sheet_mb`). c1178 is weighed, before → after: under 3.4 million at 0.04 µm 8,460 → 5,260 MB, under 2 million 5,200 → 3,480, under 1.2 million at 0.07 µm 3,195 → 2,385, under 1.1 million 2,978 → 2,267 (it peaked at 2,535 MB here in 2.19.2's measurement, now 1,576), each still over its measured peak; the default cap's 1,288 MB is unchanged. So the heaviest request the page can make leaves the server's 9,000 MB build budget room for another build, which 8,460 did not.
- **Smoothing a large sheet holds less and is faster, with the same result to the bit.** The Taubin pass's edge list is built a side of the triangles at a time and sorted in place rather than through `np.unique` and its temporaries (78 bytes a triangle at the peak, not 108; 0.3 s, not 2.0, on 2.1 million), and the pathway no longer keeps a copy of the unsmoothed sheet beside the one it smooths and decimates.
- Nothing changes for a cap of a million or less, the app's default 400,000 among them: those builds decimate in one pass as before and keep their stored surfaces. A cap over a million names the chunked decimation in its surface key (`raw-budget:…:chunks1`), so those surfaces are built again once.
- Measured and turned down on the way (`docs/context/rejected-ideas.md`): an even share per chunk, a second pass over the result (it doubled the 99.9th percentile error at small caps), a saturating error model, slabs one block thick (their locked cut bands took 39 % of a 200,000 cap), `pyfqmr` (no arm64 wheel). Found on the way: `fast_simplification`'s threshold schedule starts above nearly every edge error in microns, so the one pass collapses in the order of the triangle array; scaling the coordinates would make it error-driven (a lead, not adopted: it changes every decimated build and lengthens the error's tail).
- Tests: `tests/unit/test_chunked_decimation.py` (new, 5: the chunks weld into one closed surface at the cap, keep the one pass's volume, area and distance from the sheet, a sheet of one chunk is the one pass to the bit, only caps over a million decimate in chunks, the pathway calls it and the default does not); the price and key tests follow the new rule.

## 2.19.3 — 2026-10-20

### The build gate weighs a Hybrid in one field by the sheet it will draw (2026-10-20)

- **A Hybrid whose outlines and discs are one field (2.7.0: Voxel remesh or Ultraliser, a cell with traced outlines) was weighed as its two halves**, the outline raster (50 bytes a voxel and 150 MB) and its disc annotations (0.3 MB each and 420 MB). But the one field contours the outlines at the discs' voxel, often far finer than the Voxel size they were rasterized at, and its raw budget is widened by the outline half's own triangles, so a cell traced mostly in outlines drew a sheet its handful of discs never priced. Measured with one build a process on this Mac (Hybrid, Voxel remesh, Voxel 0.25 µm; peak / weighed): RPC1 c2628 (26 discs, 3,978 outlines) drew 2.66 million raw triangles at 0.052 µm and peaked at 2,921 MB, weighed 783; at Voxel 0.1 µm 3.76 million, 4,254 MB, weighed 1,197; Inferior c16137 1,491 / 1,140, and at a Face cap of 1,000,000 1,482 / 1,140; RC1 c410 at 1,000,000 1,582 / 1,038. Inferior c1178 (1,277 / 1,339), RC2 c5624 (989 / 1,063) and c410 at the default cap (1,033 / 1,038) were weighed enough, and at a cap of 2,000,000 every cell was (its 6 million budget priced whole).
- **The gate now plans the field as the build does and weighs the disc half at least at the sheet it is sized to draw**, with the outline raster on top as before: the disc annotations' pieces and the outline raster at the build's Voxel size, an automatic Fine voxel no coarser than that size, the raw budget widened by the outline half's triangles, and those triangles added to the Face cap the sheet is decimated to, priced by 2.19.2's law. The plan reproduces the voxel each of the five cells' builds contoured at, and counts 1.2 to 1.5 times the raw triangles they drew. c2628 is weighed 3,293 MB (4,762 at 0.1 µm), c16137 1,869 (1,891 at 1,000,000), c410 1,256 (1,783 at 1,000,000), c1178 1,888, c5624 1,447: every build measured where the sheet sets the weight peaked 11 to 32 % under it.
- **What it costs the mesh job's request**: the plan makes the outline raster at the build's Voxel size and contours it once per copy of the cell, size and bridges, in the web process and in the one slot the render estimate makes its reference raster in: at 0.25 µm 0.1 s on c5624, 0.2 on c16137, 0.5 on c1178, 0.9 on c410 and 1.4 on c2628 (3.1 at 0.1 µm); kept, then 0.01 to 0.2 s, which is the outline count the gate already made. A raster over the estimate's own bounds (20 million voxels, or 900,000 exposed faces) is not made there, nor while the slot stays busy for 30 s, and the build is weighed at the 10 million raw triangles any budget allows, so it runs alone; a plan that fails leaves the old weight. The render estimate's Hybrid `peak_mb` is unchanged.
- Tests: `tests/unit/test_estimate.py` +4 on the offline c1178 (the weight is the planned sheet's and the build contours at the plan's voxel and draws no more; the Hybrid's plan is kept apart from the whole cell's, whose id and load serial its disc copy shares; too large or a busy slot is weighed at the most; only a one-field Hybrid is planned and a failed plan leaves the old weight), all 4 failing on 2.19.2.

## 2.19.2 — 2026-10-20

### The build gate weighs a Voxel remesh by the sheet it will draw (2026-10-20)

- **A Voxel remesh, Convolution or Ultraliser build whose raw sheet stayed under 3 million triangles was weighed by the cell's annotations alone** (0.3 MB each and 420 MB), not by the sheet a large Face cap lets it draw, so it could be started beside other builds it did not fit with. Measured with `sbfsem-measure`'s build on this Mac: RPC1 c430 at a Face cap of 1,460,000 drew 2.38 million raw triangles and peaked at 2,582 MB, weighed 2,546; Inferior c1178 at 1,100,000 drew 2.30 million and peaked at 2,535 MB, weighed 1,451. At the default cap Inferior c16137 peaked at 1,091 MB (weighed 1,000) and RC2 c5624 at 1,006 (weighed 915).
- **The gate now also prices the sheet the build is sized to draw**, the raw triangles the render estimate has named since 2.18.0 (`FieldPlanner.raw_triangles`, the build's own sizing without contouring), by the measured law (310 MB and 0.445 MB for every 1,000, 0.37 MB more when the cap decimates them), and keeps whichever price is more: c430 3,869 MB, c1178 at 1,100,000 2,978, c16137, c5624, c1178 and c430 at the default cap 1,288. Every build measured peaked 15 to 33 % under the price the sheet sets, because the sizing counts 1.2 to 2 times the triangles a build then draws. c1178 at 2,000,000 keeps its 4,151 (its 6 million budget, priced whole). The cells too small for the sheet to matter keep their price: Inferior c943 477 MB and Temporal c106 511 at the default settings (peaks 273 and 380). At a typed 0.04 µm under a Face cap of 900,000 they are weighed 579 and 577 MB (peaks 445 and 458; 477 and 511 before).
- **The decimator's copy is counted only when it runs**, when the sheet is over its Face cap or Decimate is under 1. A sheet under its cap is kept as drawn, which is what the render estimate's `peak_mb` now says too: Temporal c106 at the default cap drew 323,256 triangles, kept them all and peaked at 380 MB, which the copy would have priced at 573.
- **What it costs the mesh job's request**: nothing when the page's render estimate of the same settings has planned them, which it does as the settings change (the plans are kept beside the estimates); otherwise one plan, 0.04 to 0.07 s, and on a cell planned for the first time 0.18 to 0.54 s to make its pieces (c430, c1178). A plan that fails leaves the old price. Hybrid is weighed as before.
- Tests: `tests/unit/test_estimate.py` +4 (the price is the planned sheet's on c943 and no build draws more than it, the decimator's copy, only field builds are planned and on the page's plans, a mesh job's weight), all 4 failing on 2.19.1.

## 2.19.1 — 2026-10-20

### Render compare marks a pane's settings that will not build as set, with the fixes (2026-10-20)

- **A Render compare pane's options panel now marks the settings that will not build as set, as the 3D render panel has since 2.18.0** (the user's request of 2026-10-20, which 2.18.0 met for the 3D render alone). The layer's controls to change turn black with red text, and a row at the top of the panel says why, for the cell the picker names, and lists the fixes, best first: a Closed curve or Hybrid Voxel size past a limit (Voxel marked, and Join bodies or the smoothing when the server's memory is the limit), or a typed Fine voxel the Face cap holds coarser under Voxel remesh, Convolution or Ultraliser (Fine voxel, and Face cap when a larger cap would help). The answers are the server's estimates the 3D render reads, from the one cache the two tabs share, so a size already asked about in either is not asked again. **A fix changes only the layer the panel edits**, as if typed (a Voxel size it sets becomes the layer's own, kept across cells): the other layers and panes and the 3D render panel keep their settings, and nothing is built until Compare. Measured on c943 (Inferior): Fine voxel 0.02 µm under Face cap 20,000 is held to 0.0266 µm; the row offers Face cap 360,000 (1.1 M raw triangles, about 1.2 GB), Face cap 0 (about 781 MB) and Fine voxel 0.0266 µm; with the first picked, Compare built 0.02 µm as typed (360,000 triangles, not coarsened). The cost chip's hover also names the Face cap that would build an automatic Fine voxel at the annotations' voxel, as the 3D render's does. Code: `compareoptions.js` (`OptionsPanel._estimate`, `_conflicts`; the chip and the marks read one estimate), `compare.js` (`_fixPicked`), `conflictpanel.js` (the row's id is the 3D render panel's alone).
- Tests: `tests/js/test_compare.mjs` (+3: a field layer's marks, its fixes in order and one picked into that layer only, the other pane untouched and nothing built; a Closed curve layer's Voxel and Join bodies, the second fix setting both and the size becoming the layer's own; no row without estimates). `tools/check_app.py --only compareconflicts` (new, 11, headless Chrome on a dev server of this tree): the marks are rgb(0, 0, 0) with rgb(255, 0, 0) text on the field and its box, the row is the pane's own (the 3D render's stays hidden, one element has its id), a real click on the best fix fills that layer and its boxes and clears the marks, Compare then builds the typed voxel, and the Closed curve case marks and fixes both settings. Unchanged and passing in the same run: `conflicts` (9), `voxel` (19; it covers the pane's cost chip, which now reads the same estimate), `compare`, `comparekeys`, `comparestate` and `comparetoolbar` (39); 79 in all, nothing thrown. Docs: `docs/user-guide.md` (*Render compare*, *Settings that will not build as set*).

## 2.19.0 — 2026-10-20

### A view cube in the corner of the 3D view, as in Fusion 360 (2026-10-20)

- **A cube in the top-right corner of the 3D view stays where it is and turns with the view** (asked for 2026-10-20: "a stationary X Y Z coordinate cube, identical to the one in Autodesk Fusion 360 … double clicking rotates the viewport to that plane"). Its faces are labeled with the volume's axes (+X, −Y, +Z …), with an X/Y/Z tripod in the Axes helper's colors from the corner nearest the volume's origin. **Double-click** a face to look straight down an axis (the six faces are the XY1 to YZ2 buttons exactly, up included), an edge for the 45° view between two faces (Z as upright as the view allows), a corner for the isometric view between three. The part under the pointer lights blue and is named under the cube; a single click turns nothing. Dragging the cube orbits (about a quarter turn for its width), the house is Reset view, and looking straight at a face, four triangles turn to the face beside it and two curved arrows turn the picture a quarter. A turn glides there (0.22 s, up to 0.6 s for a half turn; none with reduced motion) about the same pivot a viewpoint button uses, so what is in the middle of the picture stays there at its size; each turn and drag is one undo step. Under Flip Z the labels and tripod follow the volume's Z. **View cube** in the toolbar, beside Axes, shows or hides it (on by default, kept with the session); the readout row and the notices give it the corner. It is drawn with CSS 3D transforms over the render, not with WebGL: no extra context (the page has 16, shared with the Render compare panes), and never in a snapshot or a video. Code: `static/js/viewcube.js` (new: the hit test casts the pointer's ray against the cube itself, the views, the quarter turns, the labels), `Renderer3D.turnTo` / `viewFrame` / `spinBy` / `onFrame`; `setViewpoint` and the cube share `_viewPivot` and `_placeView`.
- **Viewpoints in a row keep their pivot again.** After a view is placed, OrbitControls moves the camera and its target by a float bit or two over the next frames (2e-14 µm on c943 after XY1; a bit a frame after XZ1), and the check that nothing had moved since the last viewpoint compared exactly, so it measured the depth again and the pivot crept (the creep it was written against: 33.7 to 43.4 µm over seven buttons on RPC1 c2628). It now allows a billionth of the scene's radius. Measured in the browser check: nine quarter turns of the cube leave the pivot where it was, and XY1 pressed after the cube's +Z puts the camera exactly where the cube did.
- **A drag begun within 350 ms of the end of another camera move was caught halfway in the undo history.** The end of every camera gesture took its undo step at once and then a second one 350 ms later (through `persist`), which landed mid-drag when the next drag had begun by then: Undo then stepped to a view half-way through it. The end of a gesture now only saves the session. Reset view and a viewpoint button settle a view cube turn still under way rather than being overwritten by it.
- Tests: `tests/js/test_viewcube.mjs` (new, 23: all 26 parts hit at the middle of their own view, the zone bounds, faces against the renderer's own viewpoint table, no face's text mirrored from any view, the quarter turns, Flip Z, the axis letters behind the cube hidden and on the stage from every direction). `tools/check_app.py --only viewcube` (new, 24 checks with a real mouse; the drag's step failed before the history fix, and XY1 after the cube's +Z before the pivot fix). Unchanged and passing: `check_app.py --only orbit,keys,undo,twod,hold,locate,sheets` (37), `check_renderer.py` (70). Docs: `docs/user-guide.md` (View cube).

## 2.18.0 — 2026-10-20

### Settings that will not build as set are marked before Apply, with the ways to fix them (2026-10-20)

- **The render panel now says before Apply when a combination of settings will not build as set, marks the controls to change black with red text, and lists what to change, best first** (the user's request of 2026-10-20). A row at the top of the panel names each selected cell and why; each fix is a button that puts its settings into the controls, and Apply then builds them. Nothing changes for settings that build as set. Two cases, both read from the server's estimate of each selected cell (`GET .../render-estimate`):
  - **Voxel remesh, Convolution and Ultraliser: a typed Fine voxel the build would contour coarser.** Until now the page learned it from the finished mesh's notice, after the build. The whole-cell grid's voxel is held to the raw triangles the Face cap allows (three for each one kept, at most 10 million), to the field evaluations those allow, and to 0.02 µm. The server now runs the build's own sizing on the build's own pieces without contouring (`unify.plan_voxel`, `estimate.FieldPlanner`) and answers the voxel the build would use and why, the least Face cap that builds the typed voxel (to 10,000 triangles), Face cap 0, the finest any budget allows, and each one's raw triangles and memory. Fine voxel is marked, and Face cap when a larger cap would help. Measured: RPC1 c430 under the default Voxel remesh is built at 0.076 µm, where its annotations ask for 0.040 µm; Face cap 1,460,000 builds 0.040 µm (4.4 million raw triangles, about 3.9 GB) and so does Face cap 0 (about 2.3 GB, nothing decimated); the finest any budget allows it is 0.030 µm. Inferior c1178 is built at 0.120 µm under the default cap (its annotations ask for 0.073 µm) and can go no finer than 0.042 µm. An automatic Fine voxel the cap holds coarser is not marked, since that is what the cap is for; the cost chip's hover names the cap that would build it at the annotations' voxel. On this Mac 0.04 to 0.45 s to make a cell's pieces (c16137, c430, c1178), then 0.04 to 0.11 s an answer; on production 2.7 to 3.1 s for a cell's first answer (c430, c1178), 0.7 to 0.9 s for each new Fine voxel or Face cap, and 0.006 s for one already asked: answers are kept per copy and options and cleared with the cached renders.
  - **Closed curve and Hybrid: a Voxel size past a limit.** The chip already turned red and Apply already built each cell at the finest size that fits it; now Voxel is marked and the first fix is the size every selected cell fits at. When the limit is the server's memory and Join bodies or the smoothing is on (each only adds memory), it is marked too, and the estimate names the finer size that fits with it off (`alternatives`): Inferior c16137 at 0.008 µm on a server giving builds 3 GB, 0.027 µm as set and 0.022 µm with Join bodies off.
  - The memory the page is told for a Voxel remesh build is the sheet the cell draws (310 MB and 0.445 MB for every 1,000 raw triangles, 0.37 MB more under a cap): c16137 at 0.04 µm with every triangle kept, 1,422 MB from it, 1,429 MB measured. The build gate still prices the whole budget a cap allows.
- **A build cut short by a restart of the server was reported as one that ran out of memory, with advice to ask for a coarser setting.** On 2026-10-20 at 17:42:41 UTC a deploy stopped the service 20 s into a Closed curve build of c1178 at 0.05 µm with Curve links 1 µm (a build that peaks at 1.19 GB here; the kernel logged no out-of-memory kill), and the page said the server had most likely run out of memory. systemd stops the whole unit at once, so the build processes get the service's SIGTERM. The service now hears that signal first (`app._watch_stop`, chained ahead of uvicorn's), a build whose process dies within 2 s of it is `BuildInterrupted`, and its job is left open saying "the server is restarting": the page polls through the restart, is told by the new process that the job is gone, and asks for it again, as it already did for a job lost in a restart. A process killed while the service runs is still reported as memory.
- Tests: `tests/unit/test_render_conflicts.py` (new, 14: the voxel estimated is the voxel five builds of c943 use, coarsened or not, and why; the cap it names builds the typed voxel and one step less does not; the memory is the sheet law; the floor and the automatic voxel; answers kept and cleared; other pathways get none; Closed curve's alternatives each fit at the size they name, and none when the limit is the faces or neither is on; the route), `tests/unit/test_build_interrupted.py` (new, 6; none can run on 2.17.9, which has no `BuildInterrupted`), `tests/js/test_renderconflicts.mjs` (new, 11). `tools/check_app.py --only conflicts` (new, 10, headless Chrome): the marks are rgb(0, 0, 0) with rgb(255, 0, 0) text on the field and its box, the fixes in order, a pick fills the controls and clears the marks, Apply then builds the typed voxel with no Fine voxel notice, the Closed curve case marks Voxel and Join bodies and its other fix sets both, and a method that reads neither marks nothing. The geometry fingerprints are unchanged: the sizing was moved out of `unified_mesh` into `_size_voxel`, `_grid_maker` and `_fit_work`, which it now calls. Docs: `docs/user-guide.md` (*Settings that will not build as set*), `docs/api.md` (`render-estimate`'s `field` and `alternatives`).

## 2.17.9 — 2026-10-20

### The skeleton is made in a fifth of the time (2026-10-20)

- **A cell's skeleton was the slowest reply left after 2.17.8, and nearly all of its time was one lookup.** Splitting the cell into unbranched segments is quick. Giving each segment its annotations' sections, positions and radii was not: a pandas label lookup per segment, half a millisecond each, 87 % of the reply (RPC1 c430's 218 segments, 0.19 of 0.23 s under the profiler). They are now looked up all at once by sorted Location ID. The arrays are the old ones to the bit and in the same memory layout, so the skeleton reply is byte for byte what it was (RC2 c74420, RPC1 c430 and Inferior c1178 compared), and every surface built from discs, which segments the cell first in its build process, is the same surface made sooner (no geometry version bump; the fingerprints in `tests/unit/test_geometry_version.py` pass unchanged). The segmentation itself: c74420's 584 segments 0.27 → 0.03 s, c430's 218 0.10 → 0.01 s, c1178's 156 0.08 → 0.01 s.
- **Before → after**, on this Mac, in the process, the whole request, three in a row: RC2 c74420 (10,518 annotations, 0.84 MB) 0.28 to 0.30 → 0.05 to 0.06 s, RPC1 c430 0.11 to 0.12 → 0.02 s, Inferior c1178 0.08 to 0.10 → 0.02 s. On production, on the server itself, with no build running: c74420 0.78 to 0.81 → 0.10 to 0.27 s, c430 0.28 to 0.29 → 0.035 s, and the replies hash the same before and after. The reply is not kept as 2.17.6 keeps the outlines: made this cheaply, a kept copy would save at most 0.1 to 0.3 s a request on the largest cell, and hold memory, and the page already keeps the skeleton it was sent across a switch back (2.17.7).
- **The skeleton check is left as it is.** It costs 0.4 to 0.5 s on c74420 here and 0.9 to 1.2 s on production, every time, but it runs only when its button is pressed, its time is spread over a dozen steps (the cell's graph built three times, a median for every annotation, a distance for every link), and the length floor fetched after every check costs 9.7 s on c74420 the first time it is asked (kept after that). Tests: `tests/unit/test_geometry.py` (+3: the new lookup against pandas' on c943 and c1178, every array's values, type and layout; a missing Location ID named; repeated IDs still looked up by label).

## 2.17.8 — 2026-10-20

### Large replies are written by the fast JSON encoder (2026-10-20)

- **Every reply with a fixed shape was written twice, in the one server process every other request waits on.** pydantic turned it into Python lists and dicts, then Python's `json.dumps` turned those into text one number at a time. FastAPI writes such a reply in one pass with pydantic's own encoder, written in Rust, but only while no response class is named for the route. The app named one for every route (the class that writes `NaN` as `null`), so none took that path. 2.17.6 sent the outlines reply through pydantic's encoder by hand. Now every route with a response model does, and so does a finished job's poll (an error map, a difference, a surface sent as JSON). Replies without a model (a dict, a list) still go through the `NaN` backstop, and a non-finite number is still `null` everywhere.
- **The bytes are the same as before.** Of 45 replies (two cells; every route that sends geometry, and the analyses), 43 are identical. `/nodes` differs only in how 3 numbers (c1178) and 15 (RPC1 c430) under 1e-4 are spelled (`0.00008…` for `8…e-05`): the same values. Of the finished jobs, the surface and the difference are identical, and the error map spells 1,306 small numbers the other way.
- **Before → after**, on this Mac, in the process, the whole request. Inferior c1178: closed-curve mesh (11.7 MB) 0.63 → 0.47 s, vessels (4.0 MB) 0.137 → 0.076 s, annotation wireframe (1.9 MB) 0.107 → 0.059 s, its largest synapse mesh (1.4 MB) 0.052 → 0.031 s, `/nodes` (0.75 MB) 0.033 → 0.023 s. RPC1 c430: annotation wireframe (2.1 MB) 0.128 → 0.077 s. A finished job's JSON poll, c1178: error map (3.0 MB) 0.088 → 0.020 s, difference (1.5 MB) 0.042 → 0.011 s, surface (5.9 MB; clients other than the page, which takes the binary) 0.115 → 0.051 s. On production, on the server itself (the two warm requests of three): RC2 c74420's annotation wireframe (5.3 MB) 0.65 to 0.86 → 0.45 s, its largest synapse mesh (1.8 MB) 0.13 → 0.08 s, `/nodes` (3.3 MB) 0.23 to 0.42 → 0.17 to 0.35 s; RPC1 c430's annotation wireframe (2.0 MB) 0.25 → 0.17 s, its largest synapse mesh (1.7 MB) 0.12 → 0.08 s. The skeleton, whose time is the building of it, is unchanged. Tests: `tests/unit/test_json_encoder.py` (new, 8; 7 fail on 2.17.6: the fast path is taken for every route with a model, a dict route keeps the backstop, the bytes are the old ones, `NaN` is `null`). Docs: `docs/api.md`.

## 2.17.7 — 2026-10-20

### A switch back draws the outlines the tab already holds (2026-10-20)

- **A Registration switch back to a setting the tab had already drawn asked the server for the cell's annotations, traced outlines and skeleton again.** The page kept one set per cell and let it go on every switch. Since 2.17.6 the server answers the outlines at once, but RPC1 c430's are still 7.6 MB (3.3 MB gzipped), and nginx compressing them and the link carrying them held up the surface's own download beside them. Now the tab keeps what it was answered by the state of the copy it came from, as the server keeps its outlines reply: the cell, its annotations as Viking last stamped them (the newest annotation, the structure row and how many annotations it has) and the moves applied to them (the summary's `positions`: the current transforms, the section correction, a person's own moves). A switch back, the Undo of an unload, and an Update from Viking that found nothing changed draw from it without a request. An edit in Viking (a later stamp or a different count, so a deleted annotation too), another setting, or a manual move is another state, and is asked for. An answer is kept only when no load of the cell was under way as it was asked or began before it came back, since a load can change what the copy holds under the same name. A tab keeps 3 million numbers of them (about 100 MB at the most), the least recently used going first; c430's three weigh 425,916, its outlines 14 MB of the page's memory. They are let go of when a new version is deployed or the server restarts, and when a workspace is opened.
- **Before → after**, production from this Mac through nginx, c430 with Show annotations and Show skeleton on, switching back between Curve fit with and without the current transforms (the server's cached surface; the page's order replayed, 4 of each in alternating pairs): 0.996 → 0.415 s from the click to everything in hand. The surface itself lands sooner too, no longer sharing the link with the outlines: its last poll 0.48 to 0.82 s → 0.17 to 0.19 s. With the display's defaults (no rings, no skeleton) only the annotations were asked again: 0.452 → 0.429 s. Tests: `tests/js/test_appcore.mjs` (+9: the key against each thing that moves an annotation and each kind of Viking edit, the weight, an answer kept, a failure or a doubtful answer not kept, the bound, a switch back, an Update with and without an edit, a load under way, and a load begun or answered while a request was out). `tools/check_shifts.py --only regswitch` 11 → 19 checks: a switch back to the setting the cell started on and to the first switch's setting, and an Update that found nothing changed, ask for nothing and draw what was kept; an Update that found the cell edited asks again. The six new checks fail on 2.17.6's front end. Docs: `docs/user-guide.md` (Registration).

## 2.17.6 — 2026-10-20

### A cell's outlines are kept, and made in a third of the time (2026-10-20)

- **A cell's traced outlines were made again for every request, and since 2.17.2 they were what a Registration switch back waited for.** The server rebuilt the whole outlines reply each time it was asked, even for a copy it had just answered, and even when the outlines had not moved. The cost was not the curves: RPC1 c430's 897 outlines and Inferior c1178's 155 are Viking's own registered curves, drawn as they are and read in 0.01 s. It was turning 185,771 points into 7.6 MB of JSON, one number at a time, in the one process every other request waits on. Now the reply is kept as it was sent, keyed by what decides it, as a surface on disk is: the cell's annotations as Viking's StructureFreshness names them, and the moves applied to them (the summary's `positions`). A copy loaded again at positions the server has seen, such as a switch back to a Registration setting, is answered at once. An edit in Viking, another setting, or a manual move makes it anew. A cell with no stamp (an imported file) is made each time. Up to 128 MB of replies are kept, the least recently used going first; clearing cached renders in Settings clears them too.
- **The reply is also made in a third of the time when it is made.** Each outline is splined once, not five times (its area, equivalent diameter and centroid each splined it again), and the JSON is written by pydantic's encoder instead of Python's. The bytes are the same as before on c430 and c1178 (whole cell, `spline_points=8`, and one section).
- **Before → after**, c430 (7.63 MB, 3.34 MB gzipped). On this Mac, in the process: 0.45 s a request → 0.16 s the first time, 0.003 to 0.007 s after that and on a switch back. On production from this Mac through nginx, 2.17.5: 0.94 to 1.16 s to the first byte (1.47 to 1.69 s in all) for every request, on the held copy, after a switch and after a switch back alike → 2.17.6: 0.020 to 0.026 s to the first byte (0.55 s in all, now nginx compressing the reply and the link carrying it) on the switch back and on every later request; a copy's first request, which makes the reply, 0.39 s. Inferior c1178 on this Mac: 0.04 s, then 0.003 s. Tests: `tests/unit/test_closed_curve.py` (+5: the reply is the outlines and their measures, as Python's encoder wrote them; kept until the annotations or their positions change, and the first reply again on the way back; an unstamped cell made each time; the budget and Settings' clear; `measures` is the three properties). Docs: `docs/api.md`.

## 2.17.5 — 2026-10-20

### While corrections are paused, no volume is asked (2026-10-20)

- **While the correction service was paused because it could not be reached, cells of a volume loaded in the last ten minutes were still sent to it.** After the service cannot be reached (gRPC's own `UNAVAILABLE`, a missed deadline, or an `UNAVAILABLE` that names no volume), it is not asked again for 120 s. A volume whose correction sets had been asked for in the last ten minutes was asked anyway, because its sets still counted as fresh. Only volumes not loaded recently were refused: RC1 c476 was asked during the pause and RC2 was refused (measured on 2.17.2 while 2.17.3 was being built). Against a host that drops traffic, each such load waited out its deadline (120 s for Curve fit and Field + fit, 15 s for Residual field), and each failure pushed the end of the pause later. Now no volume is asked during the pause. A cell whose offsets are on disk is corrected from them, and its hover now says the service is not answering and the offsets are kept from before; before, it said nothing. A cell with nothing on disk is drawn uncorrected at once, as a cell of a volume not loaded recently already was. Holds on one cell (2.17.1) or one volume (2.17.3) are unchanged.
- **Before → after**: the test service behind a proxy that drops traffic, timeouts 2 s, RC1 loaded just before the pause. An RC1 cell with nothing on disk took 2.004 s and sent one `CorrectStructures` under Field + fit; now 0.000 s and nothing sent. Under Residual field it took 2.007 s and sent one `CorrectPoints`; now 0.000 s and nothing sent. Together they pushed the end of the pause 4.0 s later; now 0.0 s. RC1 c476's offsets from disk had no note; now the service's error is its note. Tests: `tests/unit/test_corrections.py` (+1, 2 cases: a proxy's `UNAVAILABLE`, and the service stopped; both fail on 2.17.4). Docs: `docs/user-guide.md`, `docs/deployment.md`.

## 2.17.4 — 2026-10-20

### A drag turns the view while cells come in (2026-10-20)

- **While a Restore or an opened workspace brought cells in, a plain left-drag turned nothing; zoom and pan worked.** A restore put the saved view back only after its last cell, and until then a fresh page's camera sat on its own orbit target at the origin, where a turn has nothing to turn about. In Orthographic view, which draws on both sides of the camera's plane, the cells showed from there and zoomed and panned (both work without a distance to the target), so only rotation looked broken. That is how the user's workspace of 2026-10-20 (c1178 and c16137) is saved, and its restores took 10 to 27 s on production. The saved view now goes up when the restore starts. At the end it is put back again only if the view was not moved meanwhile; it is checked again against the cells that came in, and the scene is framed instead when it does not see them. A restore with no saved view frames on the first thing that lands, as a first load does.
- **A first load's framing at its end threw away a view turned during the load**, as a restore's end did. Both now leave a view the person moved while the cells came in (a position, target, up or zoom that differs by more than a millionth of the camera's distance: `appcore.sameCamera`); an untouched view does not drift (0 µm over 301 frames, in both views). A first load whose first cell comes from a cache, inside the waiting points' 0.6 s, is now framed on that cell; before, it stayed at the origin until the load ended.
- **Before → after** (headless Chrome, real mouse, c943 with its build held at the gate; `tools/check_app.py --only orbit`, new, 9 checks, 5 fail on 2.17.3): a 120 px drag during the restore of an Orthographic session turned the view 0.0° of 60 → 59.5°; the saved view was up during the restore: no (the camera at the origin) → yes; the end of the restore left the turned view: no → 0.006 µm from it; a turn during a first load survived its end: no (30.4 µm away) → yes; an untouched restore still ends on the saved view. Tests: `tests/js/test_appcore.mjs` (+1: the user's saved view against the controls' every-frame recompute, a pixel of pan, 0.1° of turn, a wheel notch, a roll, Orthographic switched off, and a camera aimed at nothing). Docs: `docs/user-guide.md` (loading and Restore).

## 2.17.3 — 2026-10-20

### One volume's server dropping out no longer pauses corrections for every volume (2026-10-20)

- **When Viking's correction service could not reach one volume's own server, every volume's cells went uncorrected for two minutes.** The service says so with `UNAVAILABLE` and the volume's name: "volume mapping temporarily unavailable for 'cped': Error connecting to volume server after 4 attempts: http://v2223.host.s.uw.edu/Neitz/CPED/cped.xml Connection refused" (17:31 UTC; Inferior's `v2486` at 17:29), while RC1 answered 8 of 8 calls in the same minutes. Any `UNAVAILABLE` paused the whole service for 120 s, as if the service itself could not be reached. Now an `UNAVAILABLE` that names the volume asked about holds only that volume for those 120 s, in Curve fit and Field + fit together (`CorrectStructures` maps the volume's sections for both, so both fail while its server is down). The other volumes are still asked, and so is the same volume's Residual field (`CorrectPoints` samples positions mapped here). A cell of the held volume whose offsets are on disk is still corrected from them, and its status says why they are old. An `UNAVAILABLE` that names no volume, or another one, still pauses the whole service: what gRPC says when it cannot reach the service ("failed to connect to all addresses; … Connection refused", "errors resolving …", measured) never names one. A longer hold already on the volume is kept.
- **Before → after**, with the test service answering Inferior's `CorrectStructures` with that error, one provider: 2.17.2 paused every volume for 120 s (`paused_for` true for RC1, RC2 and Cped); an RC2 cell whose sets had not been asked for in the last ten minutes was refused with Inferior's error and drawn uncorrected, and a copy of any volume drawn uncorrected was not asked again until the pause ended. 2.17.3: only Inferior is held (Curve fit and Field + fit); an RC1 cell asked next is corrected (3 of 5 annotations moved), Inferior's Residual field still answers, and Inferior is asked again once its 120 s are over. The live service answered every volume at 17:59 UTC (Cped c3 in 8.4 s, c108 in 4.9 s, RC1 c476 in 8.1 s), so the outage was replayed on the test service, not the live one.
- The correction chip's hover now says that the service could not reach this volume's own server and that cells of other volumes are still corrected, not that the service could not be reached. Docs: `docs/user-guide.md`, `docs/deployment.md`. Tests: `tests/unit/test_corrections.py` (+5, 6 cases; 4 fail on 2.17.2): the volume named is held in both structure modes while RC1 is corrected; an `UNAVAILABLE` from a proxy or naming another volume still pauses the service; offsets on disk kept with the note, a longer hold not shortened, the volume asked again after its hold; a web load held and not asked again while the Residual field loads; `names_volume` reads only the service's own answer. The test service can publish more than one volume and fail one of them. `tests/js/test_regstatus.mjs` (+1 case).

## 2.17.2 — 2026-10-20

### A Registration switch and Update from Viking bring the rings with the surface (2026-10-20)

- **A Registration switch, a change of Correction and Update from Viking drew the cell's new copy, then asked for its outlines and skeleton one after another.** The rings and the skeleton came 0.4 to 2.0 s after the surface, on cells whose outlines take that long to read (production, Voxel remesh, the cell's transforms switched on and off with Show annotations and Show skeleton on). They are now asked for once the server has taken the surface's build, as a manual move's Apply has asked since 2.16.0 (`extrasEarly` from `setRegistration` and `refetchCell`), and are in hand before the build ends. Nothing is drawn from a copy the cell has left: a second switch made while the first one's outlines are still out draws the second copy's rings and keeps nothing of the first, and a draw already replaced asks for nothing.
- **The annotations were asked for twice during a switch.** With the surface off the screen while the new copy builds, the points that stand in for it asked for the annotations 0.6 s in, beside the switch's own request, whose answer waits for the surface before it reaches the cache. Every request for a cell's annotations now shares the one of its current load (`askNodes`, `appcore.sharedRequest`): one `/nodes` per load, answered or not, and a failure is asked again.
- **Before → after on production, a switch replayed in the page's order from the user's link, the transforms on and off in turn, both orders alternated in each run (medians of 4):** Inferior c4983 (61 outlines), the surface built afresh: switch to everything in hand 2.52 → 2.05 s, the surface itself at 2.06 and 2.05 s; served from the server's cache: 0.87 → 0.66 s (the surface 0.06 s later: the requests share the link with it). RPC2 c787 (185 outlines, 1.2 MB): 12.47 → 12.21 s. RPC1 c430 (over 620 outlines, 7.6 MB): 13.43 → 11.25 s, 2.0 s of rings after the surface → none (in these two runs the old order counts the annotations' 0.06 to 0.1 s after the surface, where the old page's stand-in points had mostly fetched them during the build); from the server's cache 2.65 → 2.32 s, where the outlines' own 1.7 to 2.2 s of reading is the floor. A cell drawn without its rings and skeleton (the default) gains nothing and makes no more requests than before.
- Tests: `tests/js/test_appcore.mjs` (+3: askers of one load share its request, answered or not, and a later load sends its own; an earlier load's request never handed to a later one or another cell; a failure fails every asker and is asked again); `tools/check_shifts.py --only regswitch` (new, 11; 2 of them fail on 2.17.1's front end: the new copy's annotations and outlines asked once each during the build, for the transforms switch and for Update from Viking; the rings drawn with the surface; a second switch while the first one's outlines are held draws only the second copy's rings, and none of the first is left in the caches).

## 2.17.1 — 2026-10-20

### A cell the correction service throws on no longer holds its whole volume (2026-10-20)

- **One cell's failure in Viking's section correction service held its whole volume for ten minutes.** When `CorrectStructures` threw on a request ("Exception was thrown by handler."), every cell of that volume was drawn uncorrected in that mode for 600 s after it, even when the service answered for them. Since 2.17.0 made Field + fit the default for the Neitz volumes, one failed Cped cell left every Cped cell loaded after it uncorrected. Now an exception in the service on one cell's request (gRPC `UNKNOWN`, `INTERNAL` or `INVALID_ARGUMENT`) holds that cell and mode for ten minutes. The volume and mode are held once two different cells of it fail in a row with no answer between, as every call did on RC1 on 2026-09-24 and on Cped while its volume server was down today. Any other error from the service still holds the volume at once, and an unreachable service still pauses every volume for two minutes. A held cell's own load is still answered from its copy without asking (`paused_for(volume, mode, structure)`).
- **Before → after**, Cped in one service at Field + fit with no correction on disk, 17:36 to 17:40 UTC: c1 failed; once the service answered a direct request for c3 again (87 and 99 s later), c3 and c108 were loaded through the service that had failed c1. 2.17.0: both drawn uncorrected, "not asked again for cped until 17:46 UTC", with 512 s of the volume's hold left. 2.17.1: c3 corrected (128 of 128 annotations moved, 6.2 s) and c108 (1 of 1, 4.9 s); only c1 held, 489 s left.
- **What failed on Cped c1 was Cped's volume server, not c1.** 2.17.0 reported that c1 alone made the service throw under Field + fit. Measured again from 17:26 to 17:40 UTC, c1 answered under Field + fit 23 of 31 times, and each of its 8 failures fell in a minute in which other Cped cells failed too (c3 every time; c108 and Curve fit whenever they were asked). Viking's service said why on some of those calls: `UNAVAILABLE` "volume mapping temporarily unavailable for 'cped'", its volume server `v2223.host.s.uw.edu:80` refusing connections (Inferior's, `v2486`, at 17:29). On most it threw the same `UNKNOWN` handler exception instead. Between 17:30 and 17:34 UTC Cped answered 12 of 32 requests, RC1 8 of 8.
- Docs: `docs/user-guide.md` and `docs/deployment.md` (what is held, and for how long). Tests: `tests/unit/test_corrections.py` (+3, and two rewritten; 5 of 5 fail on 2.17.0): a cell the service throws on leaves c1178 of its volume corrected, the held cell itself not asked again; a second cell failing in a row holds the volume; an answer between two failures, or a failure whose hold is over, keeps it asked; a `PERMISSION_DENIED` holds the volume at once. `CorrectionsError.code` carries the gRPC status's name, and the test service fails only the structures it is told to, with the code it is told to.

## 2.17.0 — 2026-10-20

### The Neitz lab's cells are corrected by Field + fit (2026-10-20)

- **A cell of a Neitz lab volume (Inferior, Nasal, Temporal, Cped) now loads with Viking's current section transforms on, Viking's section correction on and Correction = Field + fit** (the residual field, then the curve fit), the user's decision. The Marc lab's rabbit volumes (RC1, RC2, RPC1, RPC2) keep Curve fit, the default since 2026-09-24. A cell whose panel already chose a correction, and a saved session that names one, keep it. Nasal and Temporal have no transforms read here, so their cells stay at their stored positions, corrected.
- **Measured on 2026-10-20, Curve fit → Field + fit, annotations moved (median)**: Inferior c1178 2,176 → 2,431 of 2,819 (0.110 → 0.120 µm), c21768 1,461 → 1,566 of 1,680 (0.089 → 0.106 µm); Temporal c1 3,574 → 4,251 of 4,256 (0.041 µm both); Cped c3 122 → 128 of 255 (0.135 → 0.199 µm); Nasal c3 462 of 654 (0.129 µm; its Curve fit failed at that moment on Viking's side). A first fetch took 5 to 8 s in either mode, a cached one 0.2 to 0.6 s. One cell refused: Cped c1 (one annotation) makes the service throw under Field + fit ("Exception was thrown by handler") while Curve fit and Residual field answer, and the failure holds Field + fit for all of Cped for 600 s, as any mode's failure holds that mode. Other one- and two-annotation cells of all four volumes answered.
- **How**: each volume names its lab (`VolumeInfo.lab`); `SbfsemService(lab_corrections=...)` gives a lab its own default over `section_corrections`, asked through `default_correction(volume)` by a load, a held copy's check and the bulk SWC archive; the web app sets `{"Neitz": "all"}` (`SBFSEM_SECTION_CORRECTIONS_NEITZ`, default `all`). `/api/volumes` now says each volume's `lab`, `default_correction` and `default_registration`, and the page uses them: the Correction select falls back to the volume's default while the correction is off, and the Position shift's button reads **Apply field + fit** on a Neitz volume (**Apply curve fit** elsewhere) and applies that mode. The library and a bare `SbfsemService` are unchanged (off).
- **Manual moves are kept per setting**: moves made on a Neitz cell under the old default (`curvefit.1`) are kept, and come back when its Correction is set to Curve fit; under Field + fit the cell is drawn without them.
- Docs: `docs/user-guide.md` (the modes' defaults, Apply), `docs/api.md` (`/api/volumes`, the default per volume), `docs/deployment.md` (`SBFSEM_SECTION_CORRECTIONS_NEITZ`). Tests: `tests/unit/test_corrections.py` (+1: a lab's default mode, a named mode still wins, the copy tag), `tests/unit/test_web.py` (+1: the web app's defaults per volume in `/api/volumes`); `tests/js/test_compare.mjs` copies `regstatus.js`, which the shift panel now imports.

## 2.16.0 — 2026-10-20

### An Apply's rings and skeleton come during the build, and a finished build is heard of at once (2026-10-20)

- **The moved copy's annotations, outlines and skeleton were asked for one after another once its surface was drawn: 1.17 s more per Apply of Inferior c1178 on production** (0.11 s, 0.85 s of which 0.53 s was the server splining the outlines, then 0.25 s). None of them needs the surface. They are now asked for side by side as soon as the server has taken the build (`addToScene`'s `extrasEarly`, `fetchExtrasEarly`; `appcore.extrasWanted`, `startExtras`, `adoptExtras`), and are in hand about 2 s into a 5 to 7 s build. They are still drawn with the surface, in the same frame (the user's choice): until then the moves' own preview stands in, and the screen never shows two copies of the cell at once. Only what the cell's display draws is fetched (Show annotations, the Position shift layer's rings, the skeleton, the annotation wireframe), and what comes back for a copy since replaced is never kept or drawn. Asked any earlier, beside the render estimate or the build's start, the outlines held a Hybrid's estimate up from 0.17 to 1.05 s and its start from 0.15 to 1.2 s (both are Python work in the same service process), so they wait for the start's answer (`pollJob`'s new `onSubmitted`).
- **A build's end reached the page up to a second late.** The page polled 150 ms after the start, then every second, and the finished poll came 0.64 to 0.97 s after the build ended (production, 2.15.0). A poll may now wait for its job: `GET /api/mesh-jobs/{id}?wait=1` answers the moment the job is done, failed or cancelled, or after 1 s with the job as it is, and the page sends the next one at once. The wait is in the event loop and holds no thread (`MeshJobStore.wait`: the thread that ends the job wakes it through `call_soon_threadsafe`); the reply is put together in the thread pool as before. It costs the server what a poll a second did: 0.65 to 0.8 ms of CPU per followed job each second, against 0.55 to 1.25 ms (measured on the Mac's uvicorn, ten pollers for 20 s). Polling every 100 ms instead would have cost 7.6 ms and still answered up to 100 ms late. The page asks it to wait only when it came over HTTP/2 or HTTP/3 (production does): a waiting poll holds its connection, and over HTTP/1.1 (a local dev server) a browser has six per server, which a restore of six cells would fill. A server that answers at once is followed after the rest of the second, as before.
- **Before → after on production, c1178 at the app's defaults, an Apply replayed in the page's order from the user's own link, the time from the POST to the surface, rings, outlines and skeleton in hand beyond the server's own build** (2.15.0 → 2.16.0, medians): Voxel remesh 2.31 → 0.23 s (4 Applies each), Hybrid 2.32 → 0.60 s (3 and 4). Builds were 4.5 to 7.0 s before and 4.7 to 6.7 s after, not slower for the requests beside them.
- Docs: `docs/api.md` (`?wait=` on the job poll). Tests: `tests/unit/test_library_and_cache.py` (+2: a waiting poll woken as its job is done, fails or is cancelled, and let go at its timeout), `tests/unit/test_web.py` (+1: the route answers when the job ends, another request answers meanwhile, a still running job after about a second, more than 1 held to 1, the binary after a wait), `tests/js/test_polljob.mjs` (+6: `pollWaitFor`, the first poll at once, a held poll followed at once, one answered at once followed after the interval, a failed one retried after it, `onSubmitted`), `tests/js/test_appcore.mjs` (+4: what is fetched for which display, requests sent at once and a failure settling to null, nothing kept before the draw takes it, nothing kept for a replaced copy); `tools/check_shifts.py --only moves` (+3, 13: the moved copy's annotations and outlines asked once each during the build, the rings drawn with the surface, the polls waiting and no more than one a second).

## 2.15.0 — 2026-10-20

### A finished surface reaches the page as binary (2026-10-20)

- **The poll that carries a finished surface was mostly the server compressing JSON.** Measured on production for Inferior c1178 at the app's defaults (2.14.0): the reply is 12.7 MB of JSON for Voxel remesh and 16.9 MB for Hybrid, and nginx's gzip at level 5 spent about 0.6 s of CPU on it, longer than the link took to carry the 3.4 or 4.5 MB it made. The page now asks for the surface as binary (`Accept: application/x-sbfsem-mesh`): vertices as int32 steps of 1e-4 µm (the JSON's own fourth decimal), faces as uint32, `vertex_data` as float64, behind a JSON header with the job's status and the mesh's other fields (`sbfsem_web/mesh_binary.py`, read by `decodeMeshReply` in `api.js`). nginx compresses `/api/mesh-jobs/` at level 1, reading the app's reply 64 KB at a time (at nginx's default 4 KB it flushed the gzip stream on every read: 3.06 MB in 0.22 s on the server, against 2.99 MB in 0.15 s). The numbers are the JSON's to the bit: a vertex is read back as `k / 1e4` in float64, `-0.0` included, and stays float64 on the page; only the GPU buffer narrows it. The page no longer parses the JSON either (14 to 80 ms).
- **Every other client gets the JSON as before, byte for byte**, and so does a mesh the binary cannot carry exactly (a coordinate beyond ±214,748 µm or with more than four decimals, a non-finite number). A job that is still running, a failure and a measurement are JSON whatever was asked. The server holds a finished surface for its ten minutes as the binary (7.2 MB for c1178's Voxel remesh, against 12.7 MB of JSON text) and makes the JSON from it for a JSON client, the same bytes.
- **Before → after on production, the finished poll from the user's own link** (this Mac, through production's nginx, TLS and HTTP/2; median of 5): Voxel remesh 0.678 s for 3.43 MB → **0.222 s for 2.99 MB**; Hybrid 0.872 s for 4.50 MB → **0.290 s for 3.92 MB**. In Chrome, with the page's own code on production's reply: the 7.2 MB binary decodes in 4.6 ms (`JSON.parse` of the 12.7 MB JSON: 20.5 ms), and none of its 1.2 million numbers differs from the JSON's. (Measured on c1178's copies `curvefit.0` before and `all.1` after: the same surface sizes, 12.73 and 16.9 MB of JSON.) A JSON client takes about as long as before on this link (0.65 and 0.86 s) but gets its first byte later (0.46 and 0.61 s: its JSON is made from the held binary at each poll) and 22 % more bytes at level 1 (4.20 and 5.50 MB).
- Docs: `docs/api.md` (*A finished mesh as binary*). Tests: `tests/unit/test_mesh_binary.py` (new: the binary decodes to the JSON's numbers bit for bit, both zeros and int32's ends; a JSON client's bytes unchanged; `vertex_data`; an empty mesh; a running, failed or measurement job under the binary `Accept`; meshes that stay JSON), `tests/js/test_meshbinary.mjs` (new: the page's decoder against the server's replies, the `Accept` it sends, a JSON answer and one with no headers), `tests/unit/test_deploy_files.py` (+2: the poll's location at gzip level 1 with the type and the 64k read buffer, proxied as `location /`); `tools/check_renderer.py` (+4: a typed-array mesh draws, colors and picks as an Array one; without the `setIndex` fix the section throws).

## 2.14.0 — 2026-10-20

### Apply ties and smooths again only around the move (2026-10-20)

- **Smoothing again only around the move.** A build of a moved copy on the kept grid smooths (Taubin, Smooth passes) only the vertices within a few edges of a block whose triangles changed, on the faces around them, numbered in the sheet's own order; every other vertex keeps the place the last build smoothed it to (`unify.taubin_on_grid`). The neighbor sums run in vertex-index order, so the result is the whole sheet smoothed, to the bit (checked on c1178 for one annotation, a section and a soma disc, Voxel remesh and Hybrid: the final decimated surface identical). On c1178, 3,164 vertices smoothed again in 0.08 s instead of 459,301 in 0.56 s.
- **The last build's ties, where the move cannot change them.** The tie step's split into pieces (0.32 s on c1178) and its gap search (0.32 s) are skipped when the untied sheet still falls into the same pieces (the triangles around the changed blocks join the sheet around them in the same groups), the change is inside one piece, and every other piece is farther from it than **Tie gaps ≤** (`unify._reused_ties`); the ties' blocks the move left alone keep their triangles. Otherwise the gaps are searched afresh, as before. c1178's soma lies within 20 µm of its detached pieces, so a soma move searches again.
- **Decimation stays whole-cell.** It removes the cheapest edges across the whole cell until the Face cap is reached, so where it stops depends on every part of the cell; a local version would leave a seam of undecimated triangles around each move.
- **Before → after on Inferior c1178.** The build alone, in one process, on the kept grid (2.12.0's step → this one): Voxel remesh, one dendrite annotation 2.5 → 1.4 s, section 843 3.2 → 1.6 s, the soma disc 3.6 → 3.6 s (a third of the sheet changes: done whole); Hybrid, one dendrite annotation 3.5 → 1.6 s, the soma disc 3.2 → 2.6 s, section 843 3.4 → 1.7 s. Apply on the server (load and build in a build process) with no kept grid → now: Voxel remesh 6.6 → 3.0 s, 5.6 → 1.9 s, 6.0 → 5.1 s; Hybrid 7.3 → 3.3 s, 7.3 → 4.3 s, 7.5 → 3.3 s. A build that keeps its grid (move mode) pays about 0.24 s for what the next one reuses. The server log says how much was kept: "ties kept, 3,164 vertices smoothed again".
- Docs: user guide (*Only the part that moved is built again*). Tests: `tests/unit/test_grid_reuse.py` (+3, 14: local smoothing equals the whole sheet's to the bit, a second build from the first's, passes that reach past a block; the ties kept far from a gap and searched again near it or when the pieces join; c943 through the service, against the build that ties and smooths it all).

## 2.13.1 — 2026-10-20

### Viking's "Show in SBFSEM-tools" and a typed Location ID select the annotation (2026-10-20)

- **Opening a location from Viking's right-click menu, or typing a Location ID into the readout, moved the view there and left the annotation unmarked.** Both went through `gotoLocationId`, which flew the camera and filled the readout but never selected anything. Now an annotation of a loaded cell is selected: drawn yellow as a triple click draws it, named by the readout and the marker table, the arrow keys' reference, and it stays selected after the cell finishes drawing. With the cell's annotations hidden it is drawn as a ring at its radius. One on a cell that is not loaded is selected once the status line's *Load cN* button has loaded the cell.
- Tests: `tools/check_app.py --only locate` (new, 7 checks: `/open?volume=NeitzInferiorMonkey&cells=943&location=31431` on a fresh page, a typed Location ID, the same with the annotations hidden); against 2.13.0's front end 5 of them fail, against 2.13.1's none.

## 2.13.0 — 2026-10-20

### Select all annotations on a z-slice, and step it a section at a time (2026-10-20)

- **With an annotation selected (yellow, red or blue), the right-click menu offers *Select all annotations on z-slice S (same cell only)* and *Select all annotations on z-slice S*.** The first takes every annotation of the annotation's own cell on its section, the second every annotation of every loaded, shown cell of the volume on it; the rest are drawn in the annotation's color, and the annotation itself still carries the readout, the marker table's row, *Hide above / below* and the manual move. The items act on the ring the menu was opened on when it is one of the three (or of one's z-slice), else on the one the arrow keys act on; with a marker set they name its color. The one in force is ticked, and choosing it again, or `Esc`, goes back to the one annotation. The table's Z column says how many (*625 ×3*). A cell whose annotations are not shown gets a ring at each annotation's radius.
- **The arrow keys then step by section, not along the links:** to the next section above or below with annotations in the same scope, all of them. From the yellow z-slice `↑`/`↓` start a red or blue z-slice, a red or blue one steps on a section at a time and goes when it reaches the yellow's section, and `Shift` moves the yellow one, which stops at a marker's section and takes its place: z-slices meet and never pass. The ring that carries the readout after a step is the nearest in XY of the same cell. A marker that is one annotation still walks the links. On c1178 (Inferior Monkey): section 625 holds 3 of its annotations, `↑` makes a red z-slice of the 2 on 626, `↑` again the 2 on 627 (ΔZ +0.18 µm, +2 sec), `↓↓` brings it back to 625 where it goes; with c21768 loaded too, every loaded cell on section 1026 is 7 annotations of the two cells, all yellow.
- Tests: `tests/js/test_markers.mjs` (+6, 23: the next section each way, the ring that carries the readout, membership by cell and Location ID, a marker's step and merge, a new marker from the yellow z-slice and Flip Z, the yellow stopping at a marker); `tools/check_contextmenu.py --only zslice` (new, 15 checks with real right clicks and keys). Unchanged and green against the new front end: `check_contextmenu.py --only markers,markerthird,candidates` (54), `check_renderer.py` (66), `check_app.py` (181), `check_shifts.py --only focus,moves` (20).

## 2.12.1 — 2026-10-20

### A flared status message stays until it has been read (2026-10-20)

- **Open in Viking on a Mac sometimes said "ready" instead of "Viking client can only be run on Windows."** The busy tracker says "ready" when the last request in flight ends, whoever started it, and the freshness check a load sends as its surface lands (`POST /api/neurons/freshness`) was still in flight: in `check_app.py --only viking` it started 70 ms before the click and ended 8 ms after it, and its "ready" replaced the message before it showed. Every flared message had the same race (a registration or section correction not applied, a manual move refused, an annotation no longer in the cell). A flared message now keeps the status line against the tracker's "working…" and "ready" for 4 s, the flare's 2.4 s and a moment to read it; work still going on when the hold ends takes the line back, and an error or answer written over the flare meanwhile is left as it is (`appcore.StatusHold`).
- Tests: `tests/js/test_appcore.mjs` (+3: a request that began before the flare cannot wipe it, what the end of the hold gives back, a second flare); `tools/check_app.py --only viking` (+3, 29) holds a request open across the click so the race happens every run: on 2.12.0's front end 2 of its checks fail, on 2.12.1's none.

## 2.12.0 — 2026-10-20

### Apply builds again only where the move is; moves stay on their section; the skeleton follows (2026-10-20)

- **"Redo the portion of the render where the move is."** When move mode starts, the server keeps the whole-cell grid the cell's surface was contoured on (`GET .../grid-job`, built in the background when the surface came from a cache), and Apply builds the moved copy on that grid, contouring again only the blocks whose field the moves changed (`unify.GridState`, `grid_reuse`; a block's signature is the fingerprints of the leaves it evaluates, an outline raster's by the tiles the block reads and a cluster field's by the window of values and spline coefficients it reads). The result is exactly a full contour on that grid (tested to the bit), and the rest of the surface keeps its triangles: on Inferior c1178 99.9 % of the vertices stay where they were, where a fresh build moved all of them (its voxel follows the whole cell's area). Apply on the server, load and build in a build process, before → after: Voxel remesh, one dendrite annotation 7.8 → 4.8 s (2 of 2,454 blocks contoured), section 843's four 7.2 → 4.8 s; Hybrid, one dendrite annotation 8.9 → 5.3 s, a soma disc 8.5 → 5.6 s, section 843 10.9 → 5.3 s. A soma disc under Voxel remesh gains little (7.2 → 6.0 s): the soma is one field whose level is fitted to all of it, so all of it is contoured again, as it must be. The rest of a build (ties, smoothing, decimation, about 2 s on c1178) is still done for the whole cell. Grids are kept only for cells move mode was started on or that have moves, 512 MB at most (`SBFSEM_GRID_CACHE_MB`; c1178 holds 21 MB under Voxel remesh, 45 MB under Hybrid).
- **The cell stays on screen while Apply builds.** It used to leave the screen for the build; now the surface, rings and skeleton stay as they were and each is replaced as its new one arrives (`forgetDrawn(..., { keepDrawn })`).
- **A move stays on the annotation's section.** "The annotations move along the existing skeleton; they need to move on the plane that they are on": Xp, Yp and Zp stepped a whole section where the screen axis pointed within 60° of Z (Yp seen from the side), which carried the annotation along its own process. They now always move in the section plane, and where the axis points along Z (within about 14°) they move nothing and say to choose another axis; only Z, chosen as such, changes the section (`manualmoves.stepMove`, `IN_PLANE_MIN`).
- **The skeleton follows a move as it is made.** Its line through a moved annotation bends to where the move puts it at each step, before Apply (`manualmoves.pendingDeltas`, `nudgedSkeleton`, `Renderer3D.nudgeSkeleton`); after Apply it is the moved copy's own.
- Docs: user guide (*Moving an annotation by hand*: the axes, Applying, only the part that moved), API guide (`grid-job`, job kind `grid`), deployment guide (`SBFSEM_GRID_CACHE_MB`). Tests: `tests/unit/test_grid_reuse.py` (11: reuse equals a full contour on the grid, untouched blocks kept, a raster's and a cluster field's per-block fingerprints, the service keeps grids only when asked and within its cap), `test_web.py` (the grid job), `tests/js/test_manualmoves.mjs` (+2, and the axes: no view axis ever leaves the plane); `tools/check_shifts.py --only moveplane` (7: in the plane from the side, the skeleton bends, nothing leaves the screen during Apply).

## 2.11.0 — 2026-10-20

### One slice at a time in the markers' colors, Show in Viking, and moving a section by hand (2026-10-20)

- **One slice at a time: the plane fits its section.** It spanned the cell's whole XY box (+5 %), larger than the view when zoomed in; it is now the box of that section's annotations and the arrows drawn on it, with a 5 % margin (`shiftlayer.planeRect`), resized at each step. On Inferior c1178 the plane at section 1180 is 45 × 31 µm, at section 1114 (the dendrites' layer) 90 × 150 µm, against 215 × 220 µm before.
- **The slice in the markers' colors.** The arrows and rings of the plane's section are drawn in the selection's yellow at full strength, those above it in the red marker's color and those below in the blue one's (Flip Z swaps them), at **Off the plane** (new, 0.06 by default) of their opacity (`sliceTint`, a per-vertex alpha in the wide lines, `Renderer3D.setShiftSliceTint`); the plane's outline is yellow. With an annotation of the cell selected the plane's section turns pale yellow, so the selected one's own arrow (full yellow, wider, edged) stays apart, and the selection's fade is not laid over the slice. **Others when selected** now defaults to 0.06 too ("deemphasis ... to almost nothing"); cells that saved 0.2 keep it.
- **Show in Viking from the marker table:** a ↗ beside each red, yellow and blue row's Viking numbers opens that annotation in Viking (Open in Viking; Windows only). The table's cells are 4 px apart instead of 6, so it is 547 px wide and fits a 900 px window with the new button.
- **Moving a set by hand.** The move panel's **Move** row: *This one* (and annotations of the cell added or taken out with ⌘-click, Ctrl-click on Windows), *Its section* (every annotation on that section) or *Sections* from and to (*Red to blue* takes the markers' run). Each member gets the same step from its own earlier move (`manualmoves.membersOf`, `stepSet`, `setMoves`), the set is drawn as pale yellow rings (`Renderer3D.setMoveSet`) and counted, and *Undo these moves* takes it back. In the Manual moves list, a click on a section ticks every move on it and Shift-click ticks a run of rows.
- Docs: user guide (*Position shift*: the slice's plane and colors, the ↗; *Moving an annotation by hand*: sets, the list). Tests: `tests/js/test_shiftlayer.mjs` (+3: the plane's rect, the tint, what syncSlice hands over), `test_shifts.mjs`, `test_manualmoves.mjs` (+2: members, a set's step); `tools/check_shifts.py --only slicecolors` (5), `--only moveset` (8), `tools/check_contextmenu.py --only markers` (+2, the ↗).

## 2.11.0 — 2026-10-20

- **Smooth surface µm's hover movie showed the same picture at every value.** It framed the whole c1178 soma, 56 µm across, where the most the knob moves the surface (0.07 µm) is under a pixel. It now frames 3 µm of the soma's traced wall (Closed curve, Voxel 0.1 µm), where the pixel-wide grain is plain at 0 and gone at 0.5 µm; in that frame the creases per µm² fall 1.74 → 0.37 at 0.5.
- **Its help now says where it stops.** A vertex takes at most 20 passes, a length of about 6.7 of the mesh's edges, and past it every value builds the same surface: on Inferior c1178 about 0.65 µm under Closed curve at Voxel 0.1 µm, 0.8 µm under Hybrid at 0.1 µm, 1.3 µm under Closed curve at 0.25 µm (measured: at 0.1 µm, 0.75 to 2 all give creases 0.18 per µm² and move the surface at most 0.072 µm). Lifting the stop would not help: with none, 2 µm (195 passes) moved c1178's surface at most 0.11 µm, since Taubin takes out only grain a few edges long. Suggested: 0.25 to 0.5 at Voxel 0.1 µm, 0.5 to 1.25 at 0.25 µm; steps several sections tall are Smooth discs' and Smooth outlines' to average. No geometry changed.

## 2.10.0 — 2026-10-19

### Visualizations: a cell's whole look at one pick (2026-10-19)

- **The open cell's second line is now its Look dropdown** (it said the volume, the technique and the label; those are its hover and the volume tag's). A visualization is the whole look: every render option, the material and opacity, what is shown and every color, width and opacity of it, synapse types and Position shift included; not the cell's color, Z range, registration or manual moves. What it leaves out is the default (`visualizations.applied`). The dropdown names the visualization the cell shows exactly (the render compared as the build reads it), or *Custom look*.
- **Pre-filled from the workspaces saved on the server** (read 2026-10-19: 13 of James's, 2 of Crystal's, 2 in ALLofUS): James's Closed curve in clay with skeleton and rings (2026-10-16, without the Smooth discs and outlines those had, which move annotations), his Hybrid in glass colored by IPL depth (2026-09-18) and his faint surface with synapse ovals (2026-08-29); Crystal's skeleton and yellow rings with no surface (RC2, also ALLofUS); Becca's skeleton over the annotations, put together from her skeleton work (she has saved no workspace); and three emphases: Skeleton, Annotations, and Annotation error service (Position shift with original rings).
- **Save, delete, share, import.** *Save this cell's look as…* keeps a look in this browser (`sbfsem.visualizations.v1`, listed in Settings); *Manage, share and import…* deletes the ticked ones, saves them to a `.sbfsem-vis.json` file (only what differs from the defaults), imports such a file and applies one. A file from a newer page, or one that is not a visualization file, is refused with the reason; a render knob out of range in a file is clamped.
- **The right-click menu has the same list** (Visualizations): the chosen look is applied to that cell and, with more than one loaded, a button offers to apply it to all of them; any other click or Esc takes the offer away.
- Docs: user guide (*Visualizations: a cell's whole look at one pick*). Tests: `tests/js/test_visualizations.mjs` (6: the built-ins name only real keys and move no annotation, a save leaves out the cell's own, applying sets the whole look, matching, the store, the file); `tests/unit/test_settings_storage.py` covers the new key; `tools/check_app.py --only visualizations` (10).

### The selected annotation's shift arrow, and moving an annotation by hand (2026-10-19)

- **"I don't know which arrow is the movement of this annotation."** With Position shift on and an annotation selected, its own arrow is now drawn in the selection's yellow (the red marker's in red, the blue marker's in blue), 1.6 times as wide as the layer's, over a dark edge and over everything, with the ring where it was in the same color; whatever Only shifts above, the 2,000 cap or the slice leave out, at the layer's own exaggeration (`shiftlayer.focusMarks`, `Renderer3D.setShiftFocus`). Every other arrow and ring is drawn at **Others when selected** of its opacity (new, 0.2 by default; 0 hides them), until the selection goes (`setShiftDim`). An annotation the pair did not move has no arrow and dims nothing. The marker table has a **Shift µm** column. Measured on Inferior c1178 (428 arrows): the selected one is the only arrow at full strength; a closed curve's outline where it was is drawn in yellow beside the outline where it is.
- **Moving an annotation by hand, after Viking's correction (new).** Select an annotation and press `g` (or the right-click menu's *Move annotation … by hand*, or ✥ in the marker table): a panel under the marker table shows its X, Y, Z and section, how far it was moved, a drawing of the volume's X, Y and Z as the viewport sees them, the axis and the step. `←`/`→` move it along the axis (Shift ten steps, Alt a tenth), `1`–`7` choose X, Y, Z, Xp, Yp, Zp (the viewport's right, up and out of the screen) or Shift (along its own correction), `Enter` applies, `Esc` is done. X and Y move by the step (0.01 to 1 µm, 0.05 by default); Z by one section, since an annotation lies in its section's plane; a viewport axis moves in the section plane, or by a section where it points within 60° of Z. The chosen ring is drawn where the move puts it at once; Apply loads the cell again from the server's copy (no Viking request, 5.6 s on c1178) and everything is drawn from it, the selection and markers following their annotations.
- **Kept with the registration setting, never in Viking.** A cell keeps its moves under the Registration setting they were made under (`record.manualMoves`, by copy tag: `curvefit.1` is Curve fit with the current transforms on), in the page's saved state and its saved sessions, and with undo and redo; every load of the cell sends them (`api.setMovesProvider`), and the server applies the set of the setting it loads, after the correction, to a copy made from the plain one, named `curvefit.1.m<token>` (`sbfsem.core.moves`, `SbfsemService.load_neuron`, at most 4 such copies a cell). The mesh key's positions end `manual:<token>`, so a surface built with one set is never served for another, and the surfaces of earlier sets stay cached. `/nodes` gives a moved annotation `manual_shift_um` and `manual_dz`; Position shift's arrows still end where the correction drew it, and the readout's Viking numbers take a move back as they take the correction back.
- **The Manual moves section** of a cell lists its moves under its setting (ID, section, ΔX, ΔY, ΔZ; click an ID to select it and look at it), deletes one (✕), several (the boxes) or all (**Reset all**; the other settings' moves stay), applies the ones not yet in the render, and **Show moves** draws an arrow for each, from where the correction drew the annotation to where it was moved, at true scale.
- A fetch of a cell's annotations that was under way when the cell was loaded again is no longer kept for the new load (`nodesFor`): it put the old copy's annotations back in the cache.
- Docs: user guide (*Position shift* — the selected annotation's own arrow; *Moving an annotation by hand*; the keys), API guide (`manual_moves` in the load body, the node fields), CLAUDE.md's map. Tests: `tests/unit/test_manual_moves.py` (18), `test_web.py` (the load route), `tests/js/test_manualmoves.mjs` (10), `test_shiftlayer.mjs` (+4: the focused marks and the controller), `test_shifts.mjs`, `test_appcore.mjs`; `tools/check_shifts.py --only focus` (11) and `--only moves` (10).

## 2.9.0 — 2026-10-17

### Smoothing that moves no annotation; the two that do say so; tubes exact to their discs (2026-10-17)

- **The user, on reading Disc avg's help:** "If 'Disc avg' changes annotation locations before the render, then you have changed the shape of the cell", and only the volume's registration and the correction service should move an annotation. What they had asked for was the wireframe smoothed. After the numbers below they chose all three changes and dropped the parked "Disc avg 0.5 as the viewer's default", which stays dropped.
- **Disc avg and Path avg are now Smooth discs ×r and Smooth outlines µm**, and their help opens with "Moves the discs/the traced outlines before the surface is built (never in Viking)" and says how far. At 0.5, 72 to 91 % of a cell's discs move, a median 0.015 to 0.044 µm and 95 % under 0.10 to 0.20 µm (Inferior c1178, c16137, c943, Temporal c118); soma discs a median 0.16 to 0.24 µm, at most 0.77 µm; radii within 6 %. Smooth outlines at 0.25 µm moves a median outline point 0.019 µm (RC1 c410) to 0.070 µm (c1178's soma), 95 % under 0.13 to 0.33 µm, but 2 to 3 µm at a point where an outline changes shape sharply. For scale, the section correction moves c1178 a median 0.109 µm, at most 3.99 µm. Both stay 0 (off) in the library, the API and the app; the option keys (`curve_avg_discs`, `curve_avg_paths`) and every stored surface are unchanged.
- **Smooth surface µm (new, every method, off by default)** smooths the finished surface and moves no annotation: Closed curve's own surface step alone (`curve_average.smooth_surface`: volume-preserving Taubin passes per vertex over that length, none where a process is under 1.6 mesh edges in radius), after the technique's build and before MeshLab. Measured, the mean distance from the annotations the same within 0.003 µm and the volume within 0.4 %: Inferior c16137 under Closed curve at Voxel 0.1 µm, creases per µm² of surface 1.08 → 0.78 at 0.1, 0.51 at 0.25 and 0.32 at 0.5 (Smooth discs 1 reaches 0.45 by moving the discs), no vertex moving more than 0.02, 0.05 and 0.06 µm; c1178 under Hybrid at 0.1 µm 0.196 → 0.161 and 0.108; RC1 c410 under Hybrid at 0.25 µm 0.626 → 0.527 and 0.380; a build under a second to 3.5 s longer. It takes out fine grain, not steps in the tracing: c1178's traced soma keeps its plates, each several sections tall, even at 1 µm (its movie shows it). Under Voxel remesh it changes little (Passes already smooths that surface). The owner of each vertex is found among the 8 nearest disc centers and the outline points by k-d tree (an exact nearest-annotation search made RC1 c410's build 23.5 → 33 s; this one 23.6 → 24.3 to 25.8 s).
- **Exact tubes ° (new, off by default; Cylinder, Tube and Hybrid's discs under Voxel remesh and Ultraliser)** answers the third part of 2.7.0's *Why disc tubes come out fatter than traced outlines* in the builder. A pair of discs on a stretch running within that many degrees of straight through the sections is drawn as the hull of the two discs (`unify.DiscHull`, chosen by `unify.hull_pairs`), whose slice at each section is the disc exactly as annotated, instead of a round cone, whose end balls reach a radius past each section and stack up where discs are a section apart. Measured at 35° on eight cells under Voxel remesh: the tube through a steep disc falls from a median 1.16 to 1.73 times the disc's area to 0.98 to 1.26 (six cells with steep stretches); the mean distance from the annotations the same or up to 7 % smaller (Temporal c160 0.090 → 0.084 µm; c106 0.5 % larger); the volume up to 1.3 % smaller; but creases per µm² up to 3.6 times as many, a ring at each section where one hull meets the next (c160 0.10 → 0.37, c21768 0.15 → 0.32), most of which Smooth surface 0.5 takes back out (c21768 0.17, c118 0.16, against 0.15 and 0.13 with round cones). Not the default, because annotators draw a disc at a process's width (0.85 of the traced half-width at 212 outline-disc links), so the round cones' extra lands near the traced size on average: exact tubes are closer to the annotations, not necessarily to the cell. c1178's left process, the one in the user's screenshot, runs obliquely (none of its links within 35° of straight through), so it keeps its round cones.
- **Keys:** both new options are left out of the cache key at 0 (`UNKEYED_AT_OFF`), and Exact tubes out of a Closed curve key at any value (`READ_ONLY_BY`), so every stored surface is kept and `GEOMETRY_VERSION` stays 6.
- **Help movies:** Smooth surface (c1178's soma under Closed curve) and Exact tubes (c118's branch point under Voxel remesh) have movies of their own; the words under Smooth discs' and Smooth outlines' movies say the annotations move. An error banner names Exact tubes only when it is on.
- Docs: user guide (the table of what each method reads, *Why disc tubes come out fatter than traced outlines* with the Exact tubes table, *Averaging out the staircase* with Smooth surface), DEVIATIONS 5.15, API and backend guides, CLAUDE.md's map. Tests: `tests/unit/test_surface_smooth.py` (6), `tests/unit/test_exact_tubes.py` (4: each disc exact at its section, which pairs are hulls, a steep wobbly stretch 1.3 times its discs' area with round cones and 1.0 with hulls, the service draws them and moves no annotation, Convolution untouched); the schema, cache-key and node suites' counts and hashes re-pinned; `tools/check_curve_averaging.py` 24 of 24, `tools/check_app.py --only helpmovie,compare` 22 of 22. 1,553 tests.

## 2.8.1 — 2026-10-17

### The third marker from the yellow, and a triple click offers the ring under the pointer (2026-10-17)

- **After a red marker was stepped up, clicking the yellow ring and pressing ↓ moved the red one back instead of adding the blue one** (and the same with a blue marker and ↑). The arrows always moved the marker moved last; choosing the yellow again only drew it again. Clicking the yellow ring now (once, a triple click, or its row's dot in the marker table) makes the next ↑ or ↓ start a marker from the yellow: ↓ adds the blue one below it while the red stays, ↑ the red one beside it, in place of one already there (as a triple click on a ring above does). A click on a red or blue ring makes that one the marker the arrows move. Esc still takes the markers before the selection. `tools/check_contextmenu.py --only markerthird` repeats it with a triple and a single click: 4 of its checks fail on 2.8.0 (the three cases and the chooser below), none on 2.8.1, and the whole check, 112.
- **A triple click on a ring listed six annotations at a whole cell's zoom.** It offers every ring whose rim is within 6 px of the pointer, at most six, and at that zoom the rings of the neighboring sections are 2 to 5 px away: on Inferior c1178, 1 candidate 4 µm away, 4 at 15 µm, 6 at 30 and 60 µm, the clicked ring at 0 px and the others at 1.8 to 4.7. It now offers the rings about as near as the nearest (within 1.5 px of it, `markers.choosable`): 1 or 2 at every one of those zooms, a ring the clicked one overlaps included. A skeleton branch, a wireframe or a synapse type keeps its own 6 px reach.
- Docs: user guide (*Markers above and below*). Tests: `tests/js/test_markers.mjs` (17).

## 2.8.0 — 2026-10-16

### A Settings tab with debug tools (2026-10-16)

- **A new last tab, Settings, set apart at the far end of the tab row**, for when something looks wrong rather than for the work. The user asked for a "clear browser cache" option kept out of the normal places, with tools to clear cached renders and to restart the back end.
- **This page:** says whether the page is the build the server serves, from the `?v=` its own script was fetched with against `/api/build` (CLAUDE.md ground rule 7, the first question when a fix seems not to have arrived), and *Copy details* puts both builds, the browser and the window on the clipboard.
- **Cached files:** *Clear cached files and reload* asks the server for a `Clear-Site-Data: "cache"` answer (`POST /api/browser/clear-cache`), so the browser drops what it cached of the site and keeps its sessions, saved settings and sign-in; the session is saved first, and the page comes back to the tab with a note saying it was done.
- **Saved in this browser:** what the site keeps in the browser, by what it is for (saved sessions, render defaults, layout, colors, the Connectivity query, the dropdown style, the Viking programs seen), with sizes; *Reset the ticked items and reload* removes them from every tab of the site. A reset of the saved sessions stops this page from writing its session back on the way out (`session.stopSaving`), and the list is read again at the moment of the reset: the page saves its session just after the tab opens, so a first draft that used the list on screen removed 2 of 4 items (the browser check fails on it).
- **This server, for an admin** (`SBFSEM_ADMIN_USERS`: built-in or Viking names, any case; on production `jkuchen`; everyone where no sign-in is configured, and the machine's own loopback calls): its version, uptime, memory (the unit's cgroup on Linux), cells and surfaces held, disk cache, build processes and queue, and four buttons, each asking first and written to the journal with who pressed it: *Clear surfaces in memory*, *Clear surfaces in memory and on disk* (`SbfsemService.clear_renders`, `MeshDiskCache.clear`: cells stay loaded, a write in progress is left alone), *Replace build processes* (`recycle_build_workers`, the 2.6.5 pool replacement on request, not counted as one for memory) and *Restart the server*. Anyone else is told which account they are signed in as and where admins are named.
- **Restart:** `POST /api/admin/restart` answers 202, then stops the service the way systemd does (SIGTERM, so requests in flight finish and the shutdown runs), which exits with code 75; the unit now has `RestartForceExitStatus=75` and `SuccessExitStatus=75`, so it is started again and not logged as a failure, and a 30 s deadline ends a shutdown that hangs. A server systemd did not start answers 409 (nothing would bring it back), so a local checkout never offers it. The page saves its session, waits for a new `instance` from `/api/build` (up to 120 s) and reloads; other open pages get the "server restarted" banner they already had.
- **Guarded:** an action runs only for a body sent as `application/json` that names it (`{"confirm": "restart"}`), else 400 (FastAPI also reads a body with no type as JSON, and another site can send one of those without a preflight); the session cookies were already `SameSite=Lax`.
- Docs: user guide (*Settings: debug tools*), API guide (the routes), deployment guide (`SBFSEM_ADMIN_USERS`, the restart and the unit's exit codes), CLAUDE.md's map. Tests: `tests/unit/test_admin.py` (17), `tests/unit/test_settings_storage.py` (every key the scripts save is named in the list), `tests/js/test_settings.mjs` (9); `test_viking.py` places the four new routes with a body (none names a volume); `tools/check_app.py --only settings` (7 checks: 16 of 16 with `notice` and `twod` on a fresh server). 1,543 tests.
- The headings of 2.6.5, 2.7.0 and 2.7.1 said 2026-10-17, the UTC date; they were released on the evening of 2026-10-16, Pacific time, and now say so.

## 2.7.1 — 2026-10-16

### Kernel R/d stops at 2.5: a wider kernel loses the soma (2026-10-16)

- **Found while making the 2.7.0 help movies:** Convolution surface at Kernel R/d 3 and 4 lost Temporal c118's soma. The cause is the method's own calibration, not a fault in the code: the kernel's weight makes an infinitely long neurite keep its radius, so anything shorter than the kernel's reach sums to less than the iso-value, and a soma drawn as stacked discs is about as tall as it is wide. At mid-height of such a stack the field on its axis is 1.63 T at 2, 1.04 T at 2.5 and 0.78 T at 3, where nothing of it is left. Measured on four cells, the mean distance from the annotations' rims to the surface grows with R/d on every one (Temporal c118 0.177 µm at 1.6, 0.209 at 2, 0.389 at 2.5, 0.735 at 3, 1.225 at 4 with none of its 67 soma discs inside the surface; c106 0.261 to 1.029; Inferior c16137 0.274 to 0.859; c943 0.225 to 0.673).
- **The panel's Kernel R/d box stops at 2.5** (`convolution.MAX_PANEL_SUPPORT`), and its help says why, with the numbers: 1.6 is closer to the annotations than the paper's 2 on all four cells. A saved or typed value above 2.5 is clamped by the page as every out-of-range value is; the server still accepts up to 4, so a page open from before this release and a script keep working. No surface changes: the default stays 2 and nothing about how a value builds changed.
- Docs: user guide (the Convolution surface section, a table by R/d). Tests: `tests/unit/test_convolution_support.py` (3); `tests/js/test_renderoptions.mjs`'s clamp hash re-pinned.

## 2.7.0 — 2026-10-16

### Hybrid is one surface; Disc avg reaches the tubes; the render options' help shows what they do (2026-10-16)

- **Hybrid under Voxel remesh is one surface.** The user, on Inferior c1178 (130 traced outlines over its soma, 2,304 discs): "the top of the soma (when it switches back to disc) is a separate wireframe body". Hybrid built its two halves apart, the outlines as a Closed curve surface and the discs as a Cylinder build, and laid them side by side: five sheets, the disc-drawn soma top a closed shell sitting on the traced soma's flat top, the process leaving the soma's left end a tube laid over the traced stub, 6.1 % of the surface hidden inside the rest. Under Voxel remesh and Ultraliser the outline raster now joins the discs' whole-cell field (`unify._CurveLeaf`: the same box-smoothed occupancy whose 0.5 level the outline half was, read at every sample of the grid) and the union is contoured once. c1178 at Voxel 0.1 µm: 1 sheet, the same 829,988 triangles (the outline half's own count joins the Face cap), hidden surface 0.2 %, creases per µm² 0.370 → 0.196, the exterior distance from the annotations the same (0.244 → 0.245 µm), 6.7 → 7.0 s and a peak of 1,048 → 1,399 MB (at Voxel 0.25 µm: 519,644 triangles both, hidden 6.0 % → 0, 5.5 → 6.1 s, 1,024 → 1,258 MB). The grid is sized so the discs keep the voxel they had alone, and an automatic Fine voxel is never coarser than the Voxel size. The server's memory estimate for these builds already covers them (measured against it at 0.25, 0.1 and 0.05 µm). Under Convolution and the piece pathways Hybrid is as it was. Only a Hybrid build of a cell with traced outlines under those two pathways is built again (`facade._hybrid_token` joins its key); every other stored surface is kept and `GEOMETRY_VERSION` stays 6.
- **Why disc tubes come out fatter than traced outlines, measured.** The same user: "why the discs create such extra volume ... nearly 4x the area when it switches back to disc". c1178's left process is 4.5 to 5.2 µm² in cross-section where it is traced as outlines and 8 to 10.6 µm² in the Voxel remesh tube through its discs. Three parts: (1) the discs are not drawn too big: at 212 places in Temporal, Inferior, Cped and RC1 cells where an outline links to a disc within three sections, the disc's radius is 0.85 times the outline's half-width, at every tilt from 15° to 83°; (2) a disc records width, not height: traced in-plane processes are 0.48 to 0.70 times as tall as wide (1,209 strips, four volumes; c1178's stub 2.8 × 2.0 µm), part of it real and part the grazing sections annotators cannot trace, so nothing is squashed; (3) a tube is the union of round cones through every disc, so it takes the outer edge of every wobble of the centers and radii: a straight synthetic process with 0.1 µm and 15 % of wobble comes out 1.4 to 1.9 times its cross-section, c1178's thin discs a median 1.27 times their area, c16137's and Temporal c118's 1.13 times.
- **Disc avg ×r now reaches the tubes** of Cylinder, Tube and Hybrid's discs (`facade._averaged_discs`, the averaging Closed curve gives its circles): each disc is averaged with its neighbors along its chain of links over that many of its own radii before the tubes are built. At 0.5: c1178's median 1.27 → 1.11 times the disc's area (the upper quartile 1.85 → 1.61), c16137 1.13 → 1.09, c118 1.13 → 1.06, and the distance from the annotations stays the same or improves (c1178 0.177 → 0.168 µm, c16137 0.141 → 0.143, c118 0.108 → 0.111), in the same build time. Off (0) in the library, the API and the app, and left out of the key while 0: every surface is as it was. Envelope σ does not reach this; it smooths the soma-scale bodies only.
- **A render option's hover help shows what it does to the surface.** The user: "include a graphical movie representation of what the parameter is related to in the final wireframe/surface ... if this value gets bigger this happens ... and if this value gets smaller this happens (shown graphically)". Above the words (kept as they were, with their values for each volume and Voxel size), each of 28 options plays a short movie: one piece of Temporal c118 or Inferior c1178 built by the server's own code at a sweep of the option's values (every other option at the viewer's default for the technique it belongs to), drawn as the viewer draws a cell, surface and wireframe, from the smallest value to the largest and back. The frame's value is in its corner, the scale under it marks that frame and, with a dot, the value set now, the two ends are said in words, and each frame carries what its build measured: triangles, seconds and mean distance from the annotations. With reduce motion set, the frames are a still strip. Disc avg has a movie of its own under Closed curve. `tools/help_movies.py` makes them (29 movies, one WebP each, and `static/help/movies.json`: 2.4 MB, a movie fetched only when its help shows); `static/js/helpmovies.js` shows them; `tests/js/test_helpmovies.mjs` (10) and `tests/unit/test_help_movies.py`.
- Docs: user guide (*Hybrid is one surface*, *Why disc tubes come out fatter than traced outlines*, *Hover help that shows what a setting does*), DEVIATIONS 5.14, CLAUDE.md ground rules 12 and 13. Tests: `tests/unit/test_hybrid_field.py` (8); `tools/check_app.py --only helpmovie` (10) and `tools/check_curve_averaging.py` (17) in the browser. Found while making the movies, not changed: Convolution surface at Kernel R/d 3 and 4 loses Temporal c118's soma (mean distance from the annotations 0.20 µm at 2, 0.53 at 3, 0.86 at 4); its movie stops at 2.5.

## 2.6.5 — 2026-10-16

### Left clicks pick thin cells; a corrected copy is never shown an uncorrected surface; build workers give memory back (2026-10-16)

- **A left click picks what the right-click menu would list first.** The pick readout took the first thing one ray met, with three.js's line threshold of a micron. On Inferior c1178, 16 of 60 pixels the cell is drawn at picked nothing (the ray went between the thin processes' triangles). Beside c1178's skeleton line, 11 of 60 left clicks on c21768's surface, 14 to 25 px from the line in six views, picked c1178, because a micron is that many pixels at close zoom. Both buttons now read one list (`contextmenu.pickOf` over `Renderer3D.candidatesAt`): a surface within 4 px (`pickgeom.js`), a line within 6 px, only what the nearest opaque surface leaves in view. Now 60 of 60 and 60 of 60, empty space still picks nothing, and a ring is picked at its center, so the readout's Location ID is that ring's. A pointerdown costs 19.1 ms against the ray's 18.6 (1.84 million triangles, 400 points). `tools/check_contextmenu.py --only leftpick` repeats `thin` and `lines` with the left button: 2 of its 8 checks fail on 2.6.4.
- **The browser keys a surface on the moves its cell was given, not only on the copy asked for.** A copy's tag (`curvefit.1`) names the setting asked for. With Viking's Curve fit down (2026-10-16, 07:41 to 18:40 UTC), the cell stayed uncorrected under that same tag. Unloaded during the outage (✕ keeps a cell's surfaces for an Undo) and loaded again once the correction answered, it got its uncorrected surface back, drawn under corrected annotations. The same held for the Morphology numbers and the Skeleton check. A cell's summary now carries `positions`, the tokens of the moves applied (`null` at the stored positions), and the tab's mesh cache and `dataKey` include it. The server's disk mesh key was already right, so `GEOMETRY_VERSION` stays 6 and no surface on disk changes: the key's correction token is the offsets applied, and an uncorrected build files under the stored positions' key, which an `off` copy shares. A test pins that. Production's c1178 was corrected (2,180 of 2,435 annotations moved, median 0.109 µm, max 3.99).
- **A build process left holding too much memory is replaced.** A worker now trims its heap after every build (until now only the parent did) and reports what it still holds. One over `SBFSEM_MESH_RECYCLE_MB` (default 1024; 0 never) is let go with its pool: the builds running in that pool finish, its idle workers exit, and the next build goes to a new pool whose first worker starts at once. On production 2.6.4, one c1178 build (Voxel remesh, Face cap 3,400,000, Fine voxel 0.041 µm, 106 s) took the service from 1,122 MB to a 4,888 MB peak, and it stayed at 4,219 MB, its worker holding 2,812 MB. On 2.6.5 the same build (Fine voxel 0.042, 103 s) peaked at 3,888 MB. Its worker still held 2,125 MB with its heap trimmed, so the pool was replaced, and 5 s later the service was at 1,553 MB, its new worker at 139 MB: 2,666 MB less at rest than before. Trimming alone gave back about 690 MB of the 2,812. A new worker costs 1.2 s of spawn and imports on the server (1.0 s on an M4 Max), paid before the next build arrives, so that build runs as fast as in a worker that never left (0.32 s against 0.33 for c943 locally). A build that lost the race to a retired pool now goes to the new one, and a retired pool reports on its own queue until its last build ends.

## 2.6.4 — 2026-10-16

### A faster, lighter build-test-deploy loop (2026-10-16)

Developer tooling only: nothing a viewer sees changes.  The Mac this is built on (M4 Max, 16 cores, 48 GB) ran out of memory under parallel sessions, suites, dev servers and browser checks on 2026-10-16, and the 2.6.3 deploy ran past 10 minutes.  Measured on a quiet machine before and after.

- **The suite runs in parallel.** pytest-xdist is in the `dev` extra: `pytest -q -n 6 tests` runs the 1,506 tests in 67.9 s against 221.6 s serial (226.6 s before this change), at a peak of 7.1 GB across its 13 processes against 2.1 GB serial (`-n 3`: 83.7 s and 4.6 GB; `-n 8`: 59.3 s and 8.7 GB).  Serial still passes, and so do `--dist loadfile` and `worksteal`.
- **Each run gets its own cache, saves, cell-render and library directories** (`tests/conftest.py`; per worker under xdist), the cache seeded with a copy of `tests/cassettes` (7 MB).  Every app and service the tests made used the developer's own `~/.cache/sbfsem` and `~/.sbfsem`: one parallel run left 13 built meshes in the dev server's render cache, the workers shared that cache and its pruning, and the bulk SWC export tests passed only because the developer's cache held c943 from Viking (with an empty one, `test_bulk_swc_export` and the bulk archive header test fail: they fail on any other machine, and on the server).
- **`deploy/redeploy.sh` tests with `-n 6`** when xdist is installed (`SBFSEM_TEST_WORKERS` to change it), and prints how long each step took.
- **A code-only deploy reinstalls only the package.** `bootstrap.sh --quick`, which `redeploy.sh` now asks for, compares an install stamp of the synced tree (`deploy/install_stamp.py`: `pyproject.toml` without its version line, the unit, both nginx configs, `bootstrap.sh` and itself) with the one its last full run left in the venv.  The same: `pip install --no-deps --no-build-isolation .` and a restart, without the system-package check, the dependency resolution, the MeshLab proof, the unit and nginx installs or an nginx restart.  Different or missing: the full run, which writes the stamp only once the service answers.  A new directory (ground rule 10 edits the unit and `bootstrap.sh`) or dependency always gets the full run; `--full` forces it.  Install step: 13 s for the full run (the first 2.6.4 deploy, which had no stamp), 5 s quick (the next three).
- **The server's cells are re-loaded 4 at a time** (`--restore-jobs N`; `--no-restore` skips it, and open browsers restore their own).  It pays when cells wait on Viking and costs a little when they do not.  At 2.6.3 the 343 cells took 604 s one by one, because Viking's correction grids had changed that evening and every cell asked for its section correction again.  On the first 2.6.4 deploy 57 of 342 cells asked Viking (50 on RC2, whose grid changed at 22:49 UTC), at 7 to 19 s each: 167 s.  With all 342 from the disk cache, one by one took 51.1 s and 4 at a time 67.1 s, measured on two deploys of the same tree minutes apart: a load from the cache is Python work in the one service process, so four at once share it (median 0.29 s a cell against 0.07 s).
- **Deploys of 2.6.4**, all on the server's 342 cells: 257 s with the tests (checks 69 s, snapshot 3 s, sync 2 s, full install 13 s, restore 170 s with 57 cells asking Viking); then without tests and with the quick install, 89 s (restore 79 s, 45 cells asking Viking again), 63 s (restore one by one, 53 s, all from disk) and 79 s (restore 69 s, all from disk).  The 2.6.3 deploy ran 627 s on the server alone (bootstrap from 22:42:01 UTC, the last cell back at 22:52:28), its tests apart.
- **Browser checks leave nothing running.** The shared launcher (`Chrome` in `tools/check_dropdowns.py`, used by every `tools/check_*.py`) registers each headless Chrome for Testing until it is closed; `atexit` closes what is left, and SIGTERM and SIGHUP unwind as Ctrl-C does.  Six endings with two browsers each (an exception, `sys.exit`, a `finally` that closed one, SIGTERM, SIGHUP, Ctrl-C to the process group): the old launcher left 9 browsers running (about 222 MB and 7 processes each) and 11 profiles; now none.
- **`tools/cleanup_dev.sh`** lists headless Chrome for Testing, the check profiles no browser uses, and uvicorn servers on ports 8765 to 8799 with their working directory, memory and age; `--kill` stops them (SIGTERM, then SIGKILL after 5 s) and deletes the profiles.  It found and stopped the 9 browsers above in 2 s.  Anything else listening on those ports is shown and left alone.
- **The local dev servers build in 2 child processes behind a 3,000 MB gate** (`.claude/launch.json`: `SBFSEM_MESH_WORKERS=2`, `SBFSEM_MESH_PROCESSES=2`, `SBFSEM_MESH_MEMORY_MB=3000`, through `/usr/bin/env`).  The unset defaults were already one build at a time in the server process behind 1,700 MB; the gate limits what builds together, not how large one build gets, so CLAUDE.md now says 10-million-triangle builds and measurements belong on a server.

## 2.6.3 — 2026-10-16

### Position shift: outliers are not exaggerated past Full color at (2026-10-16)

- **Only a shift up to the legend's *Full color at* is exaggerated; past it the arrow grows at true scale.** An outlier is drawn as the arrow of Full color at plus its true excess, so it is no longer k times its own length: on Inferior c1178 at Auto ×13 (Full color at 0.56 µm, the 95th percentile), the few 1.4 to 4 µm section corrections ran to the 30 µm cap and across the view; a 3.99 µm one is now 10.7 µm and a 1.4 µm one 8.1 µm, against 7.3 µm for a shift at Full color at. A longer shift is still a longer arrow (and never shorter than it is), the 10 % cap and the true-length rule for a shift longer than the cap are unchanged, and every number shown is still the true shift. *Full color at* typed higher brings the exaggeration back to longer shifts. `shifts.drawnLength` / `markScales` take it; a test pins the lengths and that they stay monotone.

## 2.6.2 — 2026-10-16

### The viewer joins a Closed curve cell's bodies by default (2026-10-16)

- **Join bodies µm starts at 5 µm in the viewer** (the user's choice; it was 0), so a Closed curve cell is one body unless its pieces are farther apart than that. At the 0.25 µm Voxel the app picks for traced cells, Inferior c1178 goes from 44 bodies to 1 and RPC1 c2628 from 70 to 1; Inferior c16137 at 0.25 µm from 98 to 2 (the app draws it at 0.05 µm, where it is one body already). The ties are surface no annotation drew: c16137's unsupported surface moves from 0.064 to 0.108 µm from the annotations. Set it to 0 to see the bodies as the grid makes them. The library and the API keep 0 (ground rule 1); a cell whose render was saved with 0 keeps it until *Defaults to selected* or *to all*.
- **Every stored surface of the other methods is still the one served.** The viewer sends every option with every build, so the outline methods' own options (Join bodies, Curve links, Disc avg; and Path avg and the two bridges outside Closed curve and Hybrid) are now left out of the cache key of a method that does not read them, at any value: a Cylinder or Voxel remesh build asked for with Join bodies at 5 µm has the key it had (a test pins it). Closed curve surfaces are built again once, joined.
- **The cost chip counts what joining adds**: about 260 bytes a triangle of build memory and a third more time (the render estimate's `JOIN_BYTES_PER_TRIANGLE`, from the measured 185 to 356 on c1178 and c2628), so the per-cell Voxel size that fits accounts for it; the browser's rough time for Join bodies is a third more, not four fifths (the ties got faster in 2.6.0's review). Hybrid, which does not join, pays nothing.

## 2.6.1 — 2026-10-16

### Render compare: the text under the grid no longer resizes the panes (2026-10-16)

The one thing the reviewers of 2.5.2 left open (2.6.0 did not touch it), as the user chose it from three options (a row of its own, one line with an ellipsis, an overlay on the panes). **The summary of a run and the status line under Render compare's grid are one line high whatever they say**, so a Compare starting, ending or failing never moves the panes. They had been two more items of the toolbar's wrapping row (Cell, Panes, Compare, Sync cameras, Error), so a long text wrapped the whole row, and each wrapped line took 29 px from the grid and rescaled every render in it. Measured on c943 with 4 panes in a window 900 px tall (the grid's height, `tools/check_app.py comparetoolbar`, a fresh server): at 900 px wide 730.9 px idle, 701.5 with a note or after a Compare, 672.1 while three panes built, 668.1 after four failures and 598.6 under a long server message; at 1440 px 766.2, 766.2, 736.8, 732.8 and 698.0; at 1920 px 766.2 in every state but the long message (715.4). Now each width has one height in every state: 700.7 px at 900 and 1000 px wide, 736.0 at 1140 to 1440, 766.2 from 1639 px up.

- **One item, one line.** `.compare-texts` (22 px) holds both texts, never wraps (`nowrap`, an ellipsis) and gives the whole of what it cuts as each text's tooltip, the way the top bar's status line already does (`app.js`, a `MutationObserver` on each). The summary keeps its words, the clock at their end; the status line gives way first.
- **Where it sits.** Beside the controls where 760 px are left for it (a window of 1,639 px or more with c943 loaded and the cell list at its usual width); under the controls, in a row of its own, below that, empty when nothing is said. The row's `flex-basis`, not its words, decides where the toolbar breaks, so a window breaks at the same width idle and running. The price is one line (30 px, 4 % of the grid) below that width, even when idle; a wider window pays nothing. At 900 px the row is 570 px: a run of three panes at once reads in full with its clock, and so do the status after a finished Compare and a note; the status line of that run and a failure of every pane are cut (the whole text is on hover).
- **"Compare" is as wide as "Stop all".** The button was 66.3 px and became 76.8 as a Compare started, which moved Sync cameras and Error by 10 px and, in a window within 10 px of the width where the text moves, swapped the two layouts as a run began (the new check, with the `min-width` taken out, finds it at 1,631 px). The button has a `min-width` of 6em (84 px) now.
- Tests: the new `comparetoolbar` section of `tools/check_app.py`, 9 checks in 12 s. The grid and the first pane's render are one height at 480, 700, 900, 1000, 1140, 1440 and 1920 px and at the two widths either side of the layout's edge, in the dark and the light theme, idle, with a note, running (the clock at 3 s, 41 s, 1 min 05 s and 12 min 05 s), done, failed in every pane, and with a 400-character message; where the text sits; the bar and the controls are one height and one place in every state; no text past the toolbar's edge; what reads in full at 900 and 1140 px; the tooltip is the text. Against 2.5.2 it passes 3 and fails 6; each of three mutants (no `min-width`, texts allowed to wrap, no tooltips) fails 3, 4 and 1. The page's "cells open on this server" offer (47 to 52 px over the view while it is up) is dismissed by the check: a fresh server has none on a script's first page and one on its second, which moved the grid by itself.
- Not changed: the *Position shift* row above the toolbar appears and goes when a pane's shift box is ticked, which resizes the grid by its own height; that is the user's own click, not a run's progress. No surface, mesh id or export changes.

## 2.6.0 — 2026-10-16

### Markers above and below the selection: red, yellow and blue, with a table of the three (2026-10-16)

- **The selected annotation is drawn yellow and is the reference; a second annotation of the same volume marked above it is red, one below it blue.** A triple click on an annotation above the yellow one makes it the red marker, below it the blue one (in place of a marker already there); one on the yellow one's own section becomes the yellow one, the markers staying. *Above* is the top of the upright view, as for *Hide above*: higher sections unless Flip Z is on, and turning Flip Z swaps the two colors. There was one light blue "second" marker since 2026-09-22.
- **`↑` / `↓` step the marker moved last** along the cell's links (with none, the first press starts one: red going up, blue going down); `Shift` moves the yellow one. A marker stepped onto the yellow annotation goes; one that passes it another way changes color when it is the only marker, and stops when the other side is taken, saying so. Moving the yellow one keeps the markers on their sides, merges one it lands on, and stops where a marker would end level with it.
- **A table under the readout, whenever something is selected**: a row for each marker that is set, red, yellow and blue top to bottom, each in its marker's color (cyan, pink and orange on cells of those colors), with the cell, the Location ID and the Viking X Y Z (a click copies either, naming the volume), the section, ΔZ in sections and in µm, and the straight-line distance from the yellow annotation in the volume. Each row's ▲ ▼ step its marker and its dot draws the ring again as when it was chosen (and makes it the one the arrows move); its ✕ removes it (on the yellow row, deselects). A selected branch, wireframe or synapse type gets a yellow row naming the annotation nearest the point.
- **The readout over the render names the marker chosen last.** It went back to the yellow annotation after a triple click chose another ring, so the click seemed to answer with the wrong Location ID and section (the reported "not positive that it's returning the same location IDs"). A selected annotation's Viking X Y Z now takes back its own section correction (on c1178 no annotation's nearest neighbor differed, so this changed no number there).
- **Hide above goes by the red marker and Hide below by the blue one**, the yellow annotation standing in for a marker that is not set, with *Hide above red and below blue (keep D µm)* for the slab between; with no marker the items read as before. `Esc` takes the marker moved last, then the other, then the selection.
- Checks: `tests/js/test_markers.mjs` (16: which a chosen or stepped annotation becomes, crossings, Flip Z, the hide levels, the rows), `tools/check_contextmenu.py --only markers` (13, real triple clicks on c1178: the colors and rows, a copy, a row's ▲, `↓`, the menu, `Esc`, and the table inside the render at 900 to 1920 px), `tools/check_renderer.py` (the red ring settles and replays like the others).

### The Voxel size is typed, estimated before building, and fitted to each cell (2026-10-16)

- **The Voxel size of Closed curve and Hybrid is typed as well as picked**: a box takes any size from 0.005 µm (the Temporal and Nasal volumes' native pixel; MATLAB rasterized at 0.01) to 1 µm, with the named sizes one click away in the list beside it (in the page on Windows and Linux, never a native popup). Enter or leaving the box sets it, Escape or anything it cannot read puts the size back, ArrowUp/ArrowDown step through the named sizes, and a saved size the list does not name shows as it is. Render compare's pane form is the same control.
- **The cost chip says what the build will cost before it is built**, from the server (`GET .../render-estimate`): triangles, the server's memory (the build plus sending it) and production seconds — "≈ 9.6 M tri · 6.1 GB · 1 min 44 s" for RPC1 c2628 at 0.025 µm (production measured 109 s). It turns amber past 60 s, past half the memory the server gives builds or past 512 MB in the tab, and red past a limit, naming the finest size that fits; the reasoning, cell by cell, is on a 2 s hover. It is asked once typing stops, once per cell and setting. The rough chip of the other methods now turns amber at 60 s too.
- **A size too fine for a cell is built at the finest size that fits that cell**, on Apply, Apply to all, a load, Copy to and in Render compare, so cells of different sizes end up at different sizes; a notice names each cell, its size and why (RPC1 c2628 asked for 0.012 µm: 445 M raster voxels and 25 M voxel faces, built at 0.021 µm, the server's own finest; Inferior c943 beside it kept 0.012). The server's refusal after rasterizing stays as the backstop.
- **The page has a limit of its own**: Chrome cannot parse a response longer than V8's longest string (536,870,888 characters; Chrome 148 parsed 536 MB and failed at 537 MB). Inferior c16137 at 0.011 µm would be about 8.3 M voxel faces, under the server's 10 M, and about 577 MB of text no tab can read; the estimate holds the page to 500 MB.
- **Measured** against builds of RPC1 c2628, Inferior c16137 and RC1 c410 from 0.1 to 0.012 µm: voxel faces within −2.1 to 0 %, raster voxels exact, triangles −7 to +9 %, build peak −2 to +36 % (it leans high), page text −2 to +16 %. The faces are scaled from one raster of the cell at 0.1 µm (in-plane as 1/size, between sections as 1/size²: exact to 0.1 % between sections) or from its last build. The first estimate of a cell takes 3–5 s and is started ahead in the background; the next ones 0.04–0.12 s.
- **Fine voxel**: the mesh says which voxel the whole-cell grid used and why (`voxel2_um`, `voxel2_coarsened`, `voxel2_reason`: floor, faces, work), and a typed Fine voxel that came out coarser is announced. A typed Fine voxel is honored down to 0.02 µm (it was 0.04, which stays the automatic one's floor, so no surface built without a typed voxel changes; a typed one under 0.04 has a cache key of its own, and `GEOMETRY_VERSION` stays 6). Temporal c106 at 0.02 µm with no cap: 1.96 M raw triangles, 947 MB; Inferior c1178 stays at 0.0414 µm, the 10 M raw budget's, whatever is typed.
- **What a review of it found, fixed before release:** the estimate makes at most one reference raster at a time in the whole server (bounded at 20 million voxels, under 0.7 GB; three cells asked at once peaked 442 MB where three at once would be about 800), and a cell that cannot have one yet gets an approximate or pending answer at once and the chip refines itself; a capped reference is kept rather than made again on every estimate; a size applied while an estimate is still out is no longer replaced when that answer arrives; a Voxel box being typed into is left alone; the build gate prices a Fine voxel typed under 0.04 µm (Temporal c106 at 0.02: 931 MB, it was counted as 511); the new cache-key marker for a typed Fine voxel is given only to builds on the whole-cell grid; an estimate asked for under 0.005 µm is refused with a 422.
- API: `GET /api/neurons/{source}/{id}/render-estimate`. MeshDTO gains the four `voxel2_*` fields. `closed_curve.curve_voxel_counter`, `finest_fitting_pixel`, `surface_fitting_pixel` and `CurveVolume.exposed`. Docs: API guide, user guide (Voxel size). Checks: `tools/check_app.py --only voxel,fine` (21), `tests/js/test_renderestimate.mjs` (11).

### Position shift: thicker arrows with a legend, help in tooltips with drawings, no transforms switch where a volume has none (2026-10-16)

- **The arrows are drawn 2.5 px wide, with a filled head and a tail that fades**, where they were one-pixel lines (WebGL ignores a line's width). Each segment is two triangles spread across the screen by a vertex shader (`fatlines.js`), and the head is a triangle a set number of pixels long that shrinks on an arrow short on the screen. **Arrow width** (1 to 8 px) is in the cell panel and in Render compare's strip. Measured across one shaft looking down Z on c1178: 3 px at 2.5, 7 px at 6, 2 px at 1. Slice windows, the inverted viewport's colors, opacity, Through the surface, Flip Z, the orthographic camera, volume offsets, the Z range, the right-click menu and Render compare's panes all work as before; the menu measures an arrow by its drawn shaft and head (it measured to barbs the wide arrows no longer draw, so a click on empty background beside a long arrow listed it).
- **A legend** sits in the render's bottom-right corner while a cell draws arrows, and top-right in each Render compare pane that does. It shows the pair and its two positions (`registered → corrected`), the exaggeration, and then the Magnitude ramp with ticks in µm (`≥0.56 µm` when some moves are longer than Full color at), the Direction wheel (+X right, +Y up, in the volume's X and Y) or the cell color. It follows the inverted viewport, moves up when the chip below it wraps, and is not shown when no arrow is drawn (Arrows off, or every move under Only shifts above).
- **No standing text in Registration and Position shift.** Each switch has a small chip (`56 moved`, `unavailable`, `427 shown`) whose 2 s hover holds the facts the panel used to print. For `unavailable` it gives the reason in plain words with the server's own message last: `NOT_FOUND no VikingXML endpoint` reads "Viking's corrections service answered that it has no Curve fit for this volume…". Render compare's strip has the same chip.
- **Help with drawings:** a help pop can draw a figure above its words (`data-help-figure`, built from constants and colored by the theme). There are twelve: the transforms switch (a section re-aligned, its annotation carried with it), the section correction (a process zig-zagging across sections pulled onto its path) and its three modes, Between (stored → registered → corrected), an arrow and Exaggerate, Original rings, Only shifts above, One slice at a time, the color modes and Full color at, and Through the surface. The section correction's help now says what the corrections service gives, and ends with what it did for this cell, read from the cell's own status.
- **"Viking's current section transforms" is shown only for volumes whose transforms are read here.** `/api/volumes` now says `has_transforms`: Inferior Monkey, Cped, RPC1 and RPC2 have them; RC1, RC2, Nasal and Temporal do not. On those four the Position shift offers the section correction alone. A session saved with the switch on still loads, at the stored positions. Library and API defaults are unchanged.
- Checks: `tools/check_shifts.py` (46) and the node suites `test_fatlines`, `test_helpfigures`, `test_shiftlegend`, `test_regstatus`.

### Closed curve volume: long links curve, separate bodies join, and the bridges are options (2026-10-16)

- **Curve links µm** (0 to 20, off by default; Closed curve) draws a link whose discs are at least that far apart as a curve through the chain instead of a straight band. A link drawn straight was a band from one disc to the next, and a chain of long links a zigzag with a corner at every disc (Inferior c1178 has 211 links of 1 µm or more, and three that cross 22 untraced sections 2.4 to 5.4 µm sideways). The curve is a cubic through both disc centers with Catmull-Rom tangents (chordal knots, in 3D) read from the chain on each side. It stays straight at a chain's end, a branch or a turn over 90°, never bends tighter than the process's radius, stays within a quarter of its length of the chord, and never turns back in Z, so each section still gets the part of the run within one section of its plane. Measured at 1 µm: c1178, 163 links curve and the median turn at their discs goes 29.1° → 12.7°, the largest departure from a chord 0.58 µm; c16137, 33 links, 17.6° → 8.7° (its zigzags are links of 0.5 to 1 µm: at 0.5 µm, 395 links, 23.1° → 7.3°). The surface moves only along those links (c1178 at 0.1 µm keeps 0.085 µm mean deviation; creases 0.844 → 0.846), for about a second.
- **Join bodies µm** (0 to 20, off by default; Closed curve) joins separate bodies of the voxel grid up to that far apart with ties along the shortest crossing, drawn into the grid and contoured again only where they reach. At the 0.25 µm the app picks for traced cells nearly every gap is a process the grid's smoothing removed, not a skipped section (c1178: 42 of 43 gaps; c2628: 61 of 69 plus 8 specks), so the bridges cannot close them. Measured at 0.25 µm, 5 µm: c1178 44 → 1 body (58 ties, about 1.5 s); RPC1 c2628 70 → 1, mean deviation 0.354 → 0.272 µm; c16137 98 → 2, its unsupported surface 0.064 → 0.108 µm (the ties are surface no annotation drew). At 0.1 µm, 2 µm: c2628 94 → 1 (397 ties, about 2.5 s, peak 741 → 1,259 MB; at 0.025 µm, 11 million triangles, 3,231 → 5,835 MB); the build gate prices it at 35 bytes a raster voxel, up to 4,940 MB (following the surface limit). The inner sheet of a cavity is never tied (it was tied out through the wall), ties are chosen within one run of sections (a tie refused across two runs no longer hid a valid one), the gap search is bounded by the reach (two 205,000-vertex bodies: 5.1 → 0.34 s), and the tiles a tie needs are allocated once (each tie had copied every tile: c2628 at 0.025 µm peaked at 10 GB).
- **Bridge skips µm and Follow links µm** (More menu; Closed curve and Hybrid) are the constants 1 µm and 5 µm made options: how wide a skip between traced sections is interpolated, and how much Z a link is followed across skipped sections (a link to the next section is always drawn, discs and traced outlines alike: at 0 a disc-traced dendrite fell into beads).
- **Every surface is as it was:** 15 of 15 Closed curve and Hybrid surfaces of c943, the cone fixture, c16137, c1178 and c2628 hash the same with the options off or at their defaults, and the options are left out of the cache key there, so `GEOMETRY_VERSION` stays 6.
- API: the four keys on `mesh`, `mesh-job`, the exports and the render-prefs bodies, and in each Render compare pane. Docs: user guide (*Long links, separate bodies and skipped sections*), DEVIATIONS 5.13, backend and API guides, two rejected ideas. Checks: `tools/check_curve_links.py` (42), `tests/unit/test_curve_links.py` (22).

## 2.5.2 — 2026-10-16

### Render compare's header, popovers and keyboard: the front-end lows of the layers review (2026-10-16)

The nine findings of the layers review that 2.4.2 left open. Each has a check that fails on 2.5.1 and passes now: a node test (`tests/js/test_compare.mjs`, 154 cases; 33 mutants, each taking one fix out by hand, are all caught) or one of three new sections of `tools/check_app.py` (`compare`, `comparekeys`, `comparestate`: real mouse and key events, 30 checks in 30 s; against 2.5.0, whose front end 2.5.1 shares, the same script passes 8 and fails 23). Two reviewers who had not written the change read it before it shipped and found defects in its first draft (names cut to nothing in a crowded header, a failure's banner still missing on four paths, the rings of a load wiped by a failure on the same load, a re-shown banner naming the wrong layer, a stale line after the grid is put back mid-run, panes out of step after a restore, an unreadable red dot in the dark theme); they are fixed below. No surface, mesh id or export changes.

- **A pane's header keeps its height.** It gained a line, and gave it back, whenever a layer started, finished or was edited. Measured with every state forced (idle, waiting, building, measuring, out of date, stopped, failed; every layer, then only the first) at 900, 1140, 1440 and 1920 px, 1 to 6 panes, 1 to 4 layers: 37 of 96 layouts changed height on 2.5.0 (78 → 102 px with four layers at 900 px; 28 → 53 px with one layer in a 3-pane window at 1140 px); none of 96 does now, with annotations off, on and in the light theme. The chips are one line that takes the width the buttons leave, and the pane's state chip, an item of the header's first line, is the first thing in that line. Where the chips do not all fit the state words shrink first, then the names, never below about three letters (no name is cut to under 25 px in 64 layouts × 6 states in both themes); where even that does not fit (168 pane-states of those) every chip is its dot and a small arrow, as in a narrow pane. The pane's own state is a dot (gray, amber or red; its tooltip says the word) where the pane has several layers, is narrow or has under 215 px for it. A narrow pane's chips take a line of their own under its buttons.
- **Tab goes the way the eye does.** With several layers the chips are on a line under the buttons, but they came first in the page's order, so Tab visited them and then went back up to the buttons. They now follow the buttons when they are on their own line and sit among them when there is one layer.
- **The annotations dot keeps the keyboard.** Toggling it rebuilt every chip of the pane, so the keyboard fell to the page and the second Space did nothing; the dot is updated in place (an open editor keeps its anchor too).
- **The layer editor stays open under its color picker.** A click on the picker's palette counted as a click away from the editor, because the picker is a page-wide popup, and closed the editor under it. Escape closes the picker only.
- **A control that disables itself, or whose menu closes, no longer drops the keyboard to the page**: Duplicate at four layers and Remove at one hand it to the editor's first control; *Render layer* in the + menu to the chip it added; *Annotations*, *Reset view*, *Save picture* and *Maximize* to the button that opened the menu; Retry to the chip.
- **The status line never names a banner that is not there.** When a layer that worked after a failed one had taken the failure's banner down, the line said "the red banner on it says why" over no banner. Whatever takes a banner down (a layer's card, work stopped, a layer removed, the annotations' banner dismissed), a pane with nothing left to do and a failed layer shows that failure, the first failed layer's, and Dismiss shows the next one's; a re-shown banner names the layer by its place now. After the Panes box changes the line says what happened (more panes: the new ones wait for Compare; fewer: "Showing 2 panes; the ones that stay keep what they show" instead of "Press Compare to fill the new panes"), and putting the grid back after one pane filled it says how the panes stand, or that a Compare is under way, instead of leaving "Pane 2 fills the grid".
- **Putting the grid back no longer moves the camera.** A Compare run with a pane maximized built the others against no size; when they came back each framed itself, and Sync copied the first of those framings over the orbit the user had arranged (c943: the pane in front at (60.9, 40.2, 170.2) went to (127.0, 35.1, 168.9), and so did the other two). The panes take their size first, with Sync held, and then the camera of the pane that was in front (or, if it never drew, of the first of the others that did: they still look the same way); with Sync off each keeps its own.
- **Popovers on a short window.** The bottom row's editor and menus ran off the foot of the window (the editor of panes 5 and 6 ended at 628 px in a window 600 px tall, at 467 px in one 360 px tall): they open above the header when there is room there, else are cut short (not under 120 px) and scroll.
- **The Compare button's tooltip says what it does** (every *layer* that is not up to date, up to three panes at a time, a pane's layers one after another, a Difference waits for the layers it measures); a test ties its number to `MAX_WORKING_PANES`.
- **A failed build leaves no rings of another load**: a pane whose last surface was just taken away showed the annotations of the load before it (or of another cell); those go, and the rings of this load, still true, stay.
- Not changed: the toolbar under the grid wraps its summary and status text by itself at 900 to 1440 px, which resizes the grid by one text line (29 px) when a Compare starts, ends or fails (678.5 → 649.2 → 619.8 px at 900 px). It is the toolbar's, not the header's; the options are in `docs/context/state-2026-10-16.md`.

## 2.5.1 — 2026-10-16

### Voxel remesh may march 10 million raw triangles, up from 3 million (2026-10-16)

- **The raw-triangle limit of Voxel remesh, Convolution surface and Ultraliser is 10,000,000** (`unify.MAX_RAW_FACES`; it was 3,000,000). A build asks for three times its Face cap (the app's 400,000 asks for 1.2 million), at least 600,000 and at most the limit; Face cap 0, which keeps every triangle, asks for the limit itself. The default render is therefore exactly what it was, and only a Face cap over 1,000,000, or none, reaches the new range. The Fine voxel and Face cap tooltips said "3 million" and did not say that the cap is what limits the voxel; both now do.
- **The evaluation budget follows it** (`unify.work_budget`): 60 million field evaluations up to a raw budget of 3 million, 20 for each triangle above it (200 million at 10 million). Measured first, the triangle limit alone did nothing: Inferior c1178 came out at 0.0745 µm instead of 0.076 µm, 2.29 million faces instead of 2.13, the same deviation (0.592 µm), because the 60 million evaluations ran out at once; c1178 needs 194 million at 0.0414 µm, the finest voxel the new limit allows it.
- **What it costs** (c1178, 4,090 µm² of surface, `sbfsem-measure`, on a Mac that was also busy, so the times are indicative): every triangle kept, 2.1 million faces 13 s and 1,256 MB at the old limit, 4.9 million 31 s and 2,467 MB at 0.05 µm, 7.1 million 60 s and 3,467 MB at 0.0414 µm: a peak of 310 MB plus 0.445 MB per 1,000 triangles. A Face cap adds the decimator's copy, 0.37 MB per 1,000 raw triangles: 7.1 million down to 3.4 million, 78 s and 5,615 MB. Ultraliser at the same voxel: 119 s, 3,305 MB. The mean deviation from the annotations is 0.59 µm at every size: a finer voxel is more triangles on the same surface. The table is in the user guide.
- **Convolution surface** gets finer with no cap, too: c1178 at a typed 0.06 µm, 0.152 µm, 561,000 faces, 24 s, 540 MB (0.245 µm, 215,000 faces, 19 s, 320 MB at the old limits).
- **The build gate prices the extra sheet.** `estimate_peak_mb` takes the Face cap (the route and a measurement job pass it): up to 3 million raw triangles the estimate is what it was; above, 500 bytes for each triangle of the budget with no cap and 1,000 under one, so a build with no cap weighs 3.5 GB more, and one capped at 3.4 million or more (the heaviest the page can ask for) 7 GB more, and runs alone under the production unit's 9,000 MB budget.
- **Stored surfaces are not served for a build that asks for more.** A build over the old limit's budget (a Face cap over 1,000,000, or none) is stored under a key that names the budget (`facade._budget_token`), so the surface a release before this one built for the same options is not answered for it; a build at or under 3 million keeps its key and its surface, and `GEOMETRY_VERSION` stays 6.
- Tests: the limit and `raw_budget`, `work_budget`, the evaluation budget following the raw one in `unified_mesh`, the key (the default cap and a million keep theirs; 2 million and none name the budget), the estimate against the production unit's budget; `test_voxel2_asks_for_a_raw_sheet_three_times_its_face_cap` now pins a cap of 2,000,000 at 6 million and 4,000,000 at the limit.

## 2.5.0 — 2026-10-16

### Closed curve volume averages out its staircase (2026-10-16)

- **Two controls beside Voxel size, Disc avg ×r and Path avg µm, average out the staircase of a closed-curve surface**: a soma that comes out as a stack of plates, a dendrite along the section plane with a tooth on its rim for every section. Both start at 0, which is off: every surface, mesh id and export is as it was (the Closed curve and Hybrid surfaces of c943, c16137, c1178, c606 and c2628, ten of them, hash the same before and after; the options are left out of the cache key while 0, so `GEOMETRY_VERSION` stays 6).
- **Disc avg ×r** (0 to 3, Closed curve) averages each disc with its neighbors along its chain of links over that many of its own radii: a 5 µm soma disc over microns of the chain, a 0.2 µm dendrite disc over a section or two; the ends of a chain stay as traced, and a chain breaks at a radius jump over 2.5×. **Path avg µm** (0 to 2, Closed curve and Hybrid) does the same for traced outlines on its own control, over that many microns along the chain: a length, not a count of sections, because sections are 70 nm apart in some volumes and 90 nm in others. The finished surface is then smoothed over the same length (a Taubin pass count per vertex: no shrinking), and not at all where a process is under 1.6 mesh edges across, so a thin dendrite is not eroded. Hybrid's discs are the Cylinder build's, so it shows Path avg alone.
- **Measured** at Voxel 0.1 µm (creases = µm of edge sharper than 45° per µm² of surface; ripple = the soma's facet ripple; distance = mean distance from the annotations): Inferior c16137, Disc avg 1: creases 1.08 → 0.45, ripple 7.6° → 3.0°, distance 0.075 → 0.081 µm, 2 s and 338 MB → 4 s and 456 MB. RPC1 c2628, Path avg 0.25 µm: creases 1.76 → 0.69, distance 0.111 → 0.138 µm (0.1 to 0.25 µm is the range to use: Path avg 0.5 µm costs 0.051 µm). **A finer Voxel size does not do this:** c16137 at 0.025 µm has more creases (2.26) and a rougher soma (14.5°) in ten times the triangles, and c2628's 0.1 to 0.025 µm cuts the distance (0.111 → 0.034) and raises the ripple (14.8° → 23.3°). The averaging moves the surface off the annotations and the deviation metric counts that as error: that is its price. Volume changes by at most 4 %, and c16137 stays one body at every strength. The ideas that were tried and turned down are in `docs/context/rejected-ideas.md`.
- API: `curve_avg_discs` (0–3) and `curve_avg_paths` (0–2) on `mesh`, `mesh-job`, the exports and the render-prefs bodies; both are in each Render compare pane's options. The build gate's memory estimate adds up to 70 % (at most 900 MB) for a build that averages (measured ×1.2 to ×1.66). `sbfsem-measure` gains a *creases* column (`meshdiff.crease_density`, `dihedral_angles`); `Mesh.taubin_weighted` takes a pass count per vertex (exact slabs past 1.5 million vertices, 60 million vertex-passes at most). Docs: user guide (*Averaging out the staircase*), backend guide, API guide, DEVIATIONS 5.12; `tools/check_curve_averaging.py` drives the controls in a browser (24 checks).

### The right-click menu finds thin cells, lists what is under the pointer, and opens when the button comes up (2026-10-16)

- **A right click on a thin cell found nothing a quarter to two thirds of the time.** The menu asked a ray where the pointer was, and a cell's processes are one to four pixels wide: of 60 pixels each was drawn at, c1178 opened its menu on 44 (Voxel remesh, and Tube), c16137 on 32 (Original) and 23 (Closed curve volume), c21768 on 48 (Voxel remesh orig). The distance from the pointer to the cell's triangles is now measured on the screen (one pass over them, the price of a ray): a surface within 4 pixels counts when none is under the pointer; rings, a skeleton branch, the wireframe, the annotation wireframe and position-shift arrows within 6. 60 of 60 in every technique.
- **With the surface hidden, nothing drawn was clickable.** The rings (0 of 12), the wireframe (0 of 12) and the annotation wireframe (0 of 24) opened no menu: no ray meets a ring or a line. **A skeleton line took the clicks of the cell behind it** (its pick was a micron in the world, 14 to 25 pixels at close zoom: 27 of 32 clicks on another cell's surface beside the line opened the line's cell). **A click where the crop had cut the cell away opened its menu** (8 of 8); **in orthographic view** the part of a cell an orbit or pan carried behind the camera's plane was drawn and unclickable (16 of 54 points).
- **A right-drag that began on a cell opened the menu and stalled the pan (macOS).** The browser asks for the menu as the button goes down; the menu now opens when it comes up, within 8 pixels of the press (it was 5, and Windows only).
- **More than one thing under the pointer is listed at the top of the same menu**, headed *Under the pointer*: annotations, a skeleton branch, a synapse type, each cell's surface, named with cell, section and volume, nearest first. Hovering lights a row's item up; a click selects it (a second annotation becomes the second marker) and the menu stays, about it: *Open in Viking* goes to that annotation exactly, *Hide above* / *Hide below* and *Deselect* are its. Every item stays; Esc closes. A submenu at the window's right edge opens to the left; a tall menu starts at the top.
- **Render compare's panes had no menu.** A right click now opens the compared cell's menu, for any layer or the annotations overlay. Checks: `tools/check_contextmenu.py` (82, real right clicks: against 2.4.2 the same script fails exactly the fix checks), `tests/js/test_contextmenu.mjs`, `tests/js/test_pickgeom.mjs`.

## 2.4.2 — 2026-10-16

### The reviewers' defects: volume access, sessions, finished renders, the Section view and Render compare's layers (2026-10-16)

- **A signed-in account could still read a volume it was not granted through `POST /api/connectivity/query`** (and, on `main` before 2.4.0, through `POST /api/neurons` and the freshness batch: 2.4.0's route checks closed those two). The router's guard read the volume from the first place a request named one (the path, else the query string, else a body) and read a body only when its Content-Type began with exactly `application/json`; the query route had no check of its own. Tried on `main`, on 2.4.0 and on the fix with an account that may open RC1 only: `?source=RC1` beside a body naming Inferior Monkey, and a body sent as `APPLICATION/JSON`, ` application/json`, `application/vnd.api+json` or with no Content-Type, answered 200 with data. The guard now reads every place (the path, each `source=` of the query string, the `source` of a JSON body of any body-carrying method, a body being JSON exactly when FastAPI takes it for JSON) and refuses the request when any of them is ungranted, and the connectivity query checks its own volume. All 31 evasions tried are 403; a granted request still reaches its route. (`GET /api/volumes/RC1?source=i` is a 403 too; no client sends that.)
- **A session being renewed no longer signs out the requests that arrive meanwhile**, and the interleaving that lost it for good is gone: a request that finds the session being renewed uses what it holds, and only the request that renews it applies the 24-hour limit.
- **An unreachable identity server no longer ends every session within the hour.** The access token falls due first (about an hour), and a failed refresh deleted the session at once, so in a real outage everyone was signed out and nobody could sign back in. A refresh that fails for a timeout, a refused connection, an unreadable discovery document, a 5xx, or a 200 that is not a token now leaves the session on its last permissions, backing off between tries, up to the 24-hour bound it already had; an explicit refusal (a 4xx) still ends it at once.
- **The final poll of a finished error map or difference is as fast as 2.3 made it** (0.29 s against 0.81 s for 250,000 numbers; an earlier change had made it 0.88 s): the job's result is dumped once, not walked by the general encoder.
- **A bulk SWC archive that ran out of time says so.** The response carries `X-Archive-Asked`, `-Written`, `-Failed` and `-Not-Attempted`, and the viewer's status line says in red that the archive holds only k of n skeletons, how many were not attempted or failed, and that `manifest.csv` names them (it used to read "Exported … .zip").
- **Saves**: the login runs before the size cap (an unsigned-in caller is answered 401 and the server no longer reads the body), and the 507 says the limit is on the body as sent. **A damaged cached mesh** (a cut-off or edited file: 542 `TokenError`s in 3,500 byte edits of a real one) is a miss and is removed, and a good one is left alone when its read fails for any other reason. **A list of several pages** (label searches, the Graffinity start set, the vessel, cone and boundary lists) is one moment or the other, never both, and the vessel overlay finds a vessel added since. Deviations carry `exterior_um`, `hidden_fraction` and `annotation_exterior_um` on the API; the packaged data readers take their arguments by name again; DEVIATIONS 5.10 and 5.11 record the 27 synapse-type colors and the one-section cone-outline slab. 1,397 tests, with a test for each of these that fails on the old code (and five mutants of the audit's own code that no test noticed now each have one).
- **The Section view signs a point by the number of bodies round it, not the parity of the crossings.** The Original and the other assembled pathways are unions of interpenetrating closed pieces, so a point inside two of them was called outside: against the server's 3-D rim test only 81.8 % of the Original's 45,732 rim points were on the same side; 99.15 % are now (the Voxel remesh's 45,730 of 45,732 are unchanged; most of the rest are points where an open end makes the in-plane rays disagree). A section asked for before the annotations arrive is kept, not clamped to 0; a view nobody has panned says when it follows the content, so two panes sharing a view stay together; the canvas fits the host's content box.
- **The error drawer**: a threshold drag ends when the chart is redrawn, or on a move with no button, and the redraw after a resize is made in the next frame (it raised "ResizeObserver loop completed" seven times in eight window sizes); a click on the chart leaves the keyboard on the grip (so Escape works), "Set at 90 %" makes a threshold from the keyboard, and a control a keypress rebuilds gives the keyboard to its replacement. The Distribution card is the shared histogram model and says what lies past its axis (about 4 % of the Original's area), a ring has the color of its surface (it was `rgb(255,176,0)` where the surface was `rgb(255,216,0)` for 0.5 µm), and the improvement headline gives both the mean change per annotation and the area-weighted one (−0.069 µm and +0.005 µm for Voxel remesh to Original on c1178: it read as "much better" where, by area, it is no better).
- **Render compare**: removing a layer while it builds (or unticking error while a stale layer rebuilds) takes the pane's progress card, and its Stop that did nothing, down; a hidden layer no longer shows its error map's rim points on nothing; a caller that has already left starts no mesh download. The 2026-10-15 incident's rule (a measurement is made from the options that built the mesh) and the per-layer switches now have tests that fail when they are broken. `tools/check_dropdowns.py`'s drag moves name the held button, as a real mouse's do (counted alone, Chrome let go of the pointer capture at the first move).

## 2.4.1 — 2026-10-16

### A cell's Closed curve surface may have 10 million voxel faces (2026-10-16)

- **The limit on a Closed curve raster's exposed voxel faces is 10,000,000, up from 3,000,000** (`closed_curve.MAX_SURFACE`; the refusal that read "would need N voxel faces … the limit is 3,000,000" reads 10,000,000). A voxel face is 1.4 to 1.9 triangles, so a surface may have up to 19 million. RPC1 c2628, which had to be coarsened to 0.044 µm, builds at the menu's 0.025 µm and its finest pixel is 0.021 µm (10,072,984 faces at 0.02). Measured on that cell, one process per build: 0.05 µm 3.4 M triangles, 10.5 s, 1.38 GB at the build's peak, 114 MB of JSON; 0.035 µm 5.9 M, 17.7 s, 2.05 GB, 203 MB; 0.03 µm 7.6 M, 27.9 s, 2.55 GB, 261 MB; 0.026 µm 9.5 M, 26.4 s, 3.16 GB, 329 MB; 0.025 µm 10.1 M, 29.6 s, 3.38 GB, 351 MB (the page makes the text from lists of numbers, 2.3 GB more at that size). In the page, at 0.025 µm: 48 s from request to parsed mesh, the tab's heap 37 → 620 MB, 1.1 s to draw 10.15 M triangles.
- **The build gate counts such a build honestly.** The estimate it reads was capped at 2,100 MB, which was exactly 3 million faces; c2628 at 0.03 µm and finer was estimated at 2,250 MB and built in 2,554 to 3,377 MB. The cap now follows the limit (`CURVE_MAX_BUILD_MB` = 120 MB plus 350 bytes for each of 1.9 triangles a face: 6,770 MB), and the production unit's 9,000 MB budget holds one build that large at a time. A test pins that the worst build fits the unit's budget and that the cap follows `MAX_SURFACE`. Nothing that built before changes (no `GEOMETRY_VERSION` bump); the page's refit to "the finest pixel that fits" reads the server's own number, so it follows.
- At the limit a surface is 520 to 650 MB of JSON and a 1.2 GB heap in the tab: **Decimate** and exports (which take the file, not the page's copy) are the levers when that is too much. The Voxel remesh's own 3 million *raw triangles* (`MAX_RAW_FACES`, the Fine voxel's auto size) is a different limit and is unchanged.

## 2.4.0 — 2026-10-16

### The selection glow settles (2026-10-16)

- **A selected ring was drawn too large and too bright, and always.** Its glow was three times the tube's radius at 30 % opacity, which a stack of rings only added up. A ring you choose (triple click, a menu row, the second marker stepping with `↑` / `↓`) is now drawn as it was, which says "this one", and settles over about a second and a half (held 0.35 s, then an ease-out over 0.9 s) to a calmer one: the tube 0.8 times as thick, the glow 2 times the base radius instead of 3 and 20 % opaque instead of 30 %. A ring that is only redrawn (the zoom changed) or previewed from the chooser's rows is drawn settled at once, so are all of them when the system asks for reduced motion, and the skeleton check's rings (dozens at a time) keep their faint glow and do not pulse. The tubes are not built again as they settle: each vertex moves in toward its path (`static/js/highlight.js`, `tests/js/test_highlight.mjs`; measured on a real ring by `tools/check_renderer.py --only glow`: tube 0.0935 → 0.0748 µm, glow 0.2804 → 0.1869 µm, opacity 0.30 → 0.20).

### The readout names the section of each marker; Open in Viking can open Viking Test (2026-10-16)

- **The second marker's readout says which section each ring is in.** With a second (blue) marker the readout read `ΔZ +0.21 µm · +3 sec`, and `+1`, `+2`, `+3` as the marker stepped; it now reads `Z 1231 → 1234 · ΔZ +0.21 µm · +3 sec`, the yellow ring's section in the yellow ring's color and the blue ring's in the blue one's (cyan and pink on a yellow cell). The same line is the status line's after an arrow-key step. A marker with no section number leaves only the Z between. `static/js/markers.js`, `tests/js/test_markers.mjs`.
- **Open in Viking knows the unsigned "Viking Test" build.** It installs beside the signed Viking as *Viking Test* and registers `viking-test://` (Viking's `VikingChannelIdentity.cs`); it reads the same query as `viking://`. A page cannot ask Windows what is installed, so the launch tab (`viking-launch.html`) notes which link took the focus and which did not, and the browser keeps that (this browser only; `static/js/vikingclient.js`). Only the signed Viking: nothing changes. **Only Viking Test:** the first open says the usual *Viking client is not installed.* and offers **Open in Viking Test** under it; one click is remembered, and from then on the item opens Viking Test directly. **Both, and both have answered here:** the first open of a session asks *Open in which Viking?* and keeps the answer for the session. **Choose Viking client…**, under *Open in Viking* in the cell menu (Windows only), asks on request, and is how a machine with both first tells the browser about the second. **Neither:** the same message and installer address as before. Elsewhere than Windows nothing here appears and the item says what it said.
- **Why the second program is a button.** Chrome refuses a launch a script starts seconds after its page loaded (*Not allowed to launch 'viking-test://…' because a user gesture is required*, measured in Chrome for Testing 148, also with "Always allow" set) and lets a click's through, so the page never starts the other program by itself. `GET /open-in-viking` takes `client=viking|test` and (with `page=1`) `then=` the other; `client=test` is always the direct link, because their `CreateCode` only redirects to `viking://`; an unknown client is a 400. `tools/check_app.py --only viking` walks the launch tab with real input and the menu's four cases (it needs "Always allow" for the server's origin in its throwaway profile, which `check_app.py` now sets: headless Chrome on macOS takes no more input once the question is open).

### Orthographic view no longer cuts cells away as they orbit (2026-10-16)

- **In Orthographic view, parts of cells vanished as if past an invisible boundary.** The orthographic camera is made with clipping planes 20,000 µm either way, so it cuts nothing, but every Reset view, view button, restored view and fly-to wrote a perspective camera's planes over them: a near plane a fraction of a micrometer in front of the camera. After a pan and an orbit about the moved pivot, the camera sweeps through the scene and everything on its side of that plane was cut: in a test, 241 of the 482 surface vertices on screen (32 to 99 of 400 on other angles) at the click of a drag. The planes of an orthographic camera now hold the whole scene on both sides of its own plane (symmetric, resized as the scene changes), at every one of those places and every frame. A perspective camera is as it was (its near plane follows the working distance, its far plane the scene). `tools/check_renderer.py --only planes` orbits, pans and resets a two-sheet scene 500 µm long in both views and counts the vertices a plane cuts; on the old code it found them in the orthographic view, now none in either; a real-mouse fuzz of 60 orbits, pans, rolls and zooms of three cells found none.

### Closed curve volume draws a cell's discs together with its traced outlines (2026-10-16)

- **A cell with traced outlines and discs is drawn whole under Closed curve.** Inferior c16137 had four closed curves traced on it at 04:21 and Closed curve then drew only those: a patch 14 × 13 µm and 0.4 µm thick in place of the cell (`volume` 40 µm³ against 450). The discs stood in as circles only for a cell with no traced outline at all. They now join in for every cell: each disc is its circle of its own radius at its XY center in its own section, with the links between discs drawn through the sections they cross, and the traced outlines keep Viking's links between them and the interpolation across skipped sections; a link from a disc to an outline is followed. A cell traced only with discs, and Hybrid (its curve half is the outlines, its disc half the disc build), are as they were. On c16137 with four outlines added in a test: the same 339,428 faces and 440 µm³ as its discs alone, 4.7 s at 0.1 µm.
- **`GEOMETRY_VERSION` is 6**: the Closed curve surface of a cell with both kinds changes, so every stored surface is built again the first time it is asked for (a cache key carries the version; nothing else about a surface changes).

### Front-end fixes from the 2026-10-15 audit, the rest of the viewer (2026-10-16)

- **Light theme: a hovered row can be read.** The right-click menu's hovered row and the Skeleton check's hovered or current row were ink on a dark fill (contrast 1.23) because `--hover` and `--border` were never defined and their dark-theme fallbacks showed through. Both themes now define `--hover` (ink on it 14.9:1 light, 10.9:1 dark) and the menu draws with `--line`. The Network graph drew its label text, halo, loaded-cell ring, selected node and selected edge in fixed light-on-dark colors (the ring and the edge were 1.2:1 on the light canvas); they are the page's ink and panel now (17.6:1) and the graph restyles in place when the system's theme changes. The synapse types' own edge colors are unchanged, and a few pale ones (UntaggedPost, Touch, GapJunction) stay faint on the light canvas.
- **A narrow window has a render again.** At 720 px or less the layout had two columns for its three children, so the drag handle took the second and the render was 220 x 0 px at 700 px (and 0 px tall at 480). The handle (which has nothing to drag when the list is a fixed 220 px) is left out there: 480 x 511 px of render at 700 px, 480 x 151 at 480 px, 400 x 118 at 400 x 800.
- **The Connectivity tab takes any number of paths.** Math.min, Math.max and push were given every index of a cell or every path as arguments, which throws from about 125,000 (the tab accepts 200,000); they are loops. The legend's boundaries take the fewest decimals that tell them apart (a scale up to 3 in six steps read 1 1 2 2 3 3, now 1, 1.3, 1.7, 2, 2.3, 2.7, 3; one topping out at 1 read seven 1s, now one step, or two (1 and 1+) when Max is set to 1 and cells go past it), and the step width is in the stylesheet only. **Matrix .csv** names each row and column as on screen (`c1178 GC ON`, `DB4 BC (12)`); the row names used to run the ID and label together with the toggle glyph.
- **Skeleton check**: when the request for the shortest path through every annotation fails, the line says so, with the reason, in red, instead of promising it for ever; the highlight's label reads Lamella, not Lamellae.
- **The Structure ID box and the server read the same strings.** Python's `\d` and ignore-case `[a-z]` took Arabic-Indic and full-width digits, the long s and the Kelvin sign, which the box refused; a number the box called unreadable was an ID on the server. The server's digit and letter patterns are ASCII, as the box's; 33 strings are run through both parsers in a test (they still differ on exotic whitespace such as a byte-order mark).
- Smaller: the dendrite-diameter chart's y axis says "Mean diameter (µm)"; the two editors in the Display panel (Edit materials, Edit gradients) no longer inherit a 10 px, line-height-1 chevron-button style, so the open summary is ink and their text is the panel's 12 px (519 and 456 px tall, from 512 and 426); the network's ConvPre is the 3D marker's red to the last digit; removed what nothing reached (`state.setOpacity`, `.cell-panel .sub`, a second `.muted.error`, two grid declarations on non-grids, an unused element id, a dead rule in viking-launch.html). Tests: tests/js/test_connectivity.mjs, tests/js/test_skeletoncheck.mjs, tests/unit/test_static_css.py (undefined tokens, contrast, a track for every visible child), test_static_colors.py (the two link-type color tables agree except five named types), test_spec_parity.py.

### Backend audit fixes: volume access, the identity server, finished renders, attached renders and the deploy files (2026-10-16)

- **An account without Inferior Monkey could load its cells by leaving "source" out of `POST /api/neurons`, and ask whether any volume's cell had been edited.** The router's guard reads only a source a request states: a load that names none defaults to Inferior Monkey, and the freshness batch names a volume per cell. Both routes now check the volume themselves (the batch answers per cell: a cell of a volume the account may not open comes back with `freshness: null` and an `error`, and Viking is not asked about it), the upload route uses the same check, and a test lists every route that takes a body and who checks its volume. So does `POST /api/connectivity/query`, which the guard alone did not cover: a body that named another volume than a granted `?source=` beside it, or that was sent as `APPLICATION/JSON`, ` application/json`, `application/vnd.api+json` or with no type, got past a guard that stopped at the first volume it found and read only a body typed exactly `application/json` (on `main` as well, and `POST /api/neurons` and the freshness batch with it). The guard now reads every place a volume is named (the path, each `source=`, the `source` of a JSON body in any spelling FastAPI reads) and refuses the request if any is not granted, and the test tries each route with the spellings, a second source and a list of cells. The load body is a model now, so a flag sent as text (`"refresh": "false"`) is false; it was true.
- **A slow or absent identity server no longer stalls the site.** Signing in and renewing a session called the identity server on the event loop, so one slow permissions answer held every request, health checks included, and every later request from that browser paid the failed call again (the audit's probe, with a 3 s outage: both requests took 3.1 s, and the next one 3.1 s again; now the health check answers in 0.1 s and the next request in 0.0 s). Renewal runs in a worker thread, one request at a time per session (a request that finds it being renewed uses the answer it holds, whatever its age: only the request renewing decides that a session is too old), a failed refresh is not tried again for a minute (the 24-hour limit on an unrefreshable session is unchanged), the sign-in callback's two identity-server calls leave the loop too, and a session file is saved through a temporary file of the writer's own. The 24 hours hold for the access token as well as the permissions: a token refresh that could not be asked, or that the identity server answered with an error that is not its refusal, used to end the session at once (the token falls due first, about an hour in, and signing back in needs the same server); now the session goes on, on its last known permissions, and only a 4xx from the token endpoint (a spent or revoked grant) signs a person out sooner.
- **A finished render waits to be collected as 41.5 MB of text, not 228 MB of Python lists** (a 400,000-vertex, 800,000-face mesh with a value per vertex; 206 MB without one), and collecting it costs 0.02 s, not 5.7 s: the job's thread makes the JSON once and the poll splices it in, byte for byte the body the poll made before. A job is set to "done" after its result (and to "error" after its reason), so a poll can no longer see a finished render with a null mesh; a finished job is swept when it is asked for or the health report is read, not only when another job is submitted. `SafeJSONResponse` walked every response for NaN before encoding (about half its time); the encoder refuses a NaN by itself, so the walk runs only when one is there (the 41 MB mesh: 2.5 s to 1.2 s).
- **Attaching a render keeps the cut and the strata coloring.** `clip_ipl`, `keep_above`, `color_by_strata` and `clip_z` were dropped by the body (the diff's, which leaves the view's own options out on purpose): a Clip IPL came back as no clip after a reload. A cut that is off is left out of the stored document. The cell ID in the three `render-prefs` paths must be a 32-bit structure ID, and the server holds at most 5,000 attached renders (507 past that).
- **Saves say what is wrong with them.** A `NaN` in a document and a saved document that is no longer readable were 500s and are 400s that name the document; an oversize document (the limit is 5 MB; nginx lets 64 MB through) is refused from its declared length with the 507 it always got, before any of it is parsed, and after the login: a caller who is not signed in is answered 401 without the body being read. The declared length is the body as sent, so a body pretty-printed or padded past 5 MB is refused though the store (which writes it with an indent) would keep it under, and the message says what the limit is on; the viewer sends compact JSON.
- **A build worker killed from outside no longer breaks every build after it.** The kernel's out-of-memory killer took a worker and left the process pool broken for good: every later build raised until the service restarted. A build that finds the pool broken when it is handed over runs in a new one; one that was running when the worker died fails with a message that says so, and the pool is made anew. A truncated, empty or otherwise damaged cached mesh (a changed byte in the file's header raised `TokenError` out of `np.load`) is a miss and is removed instead of failing that render on every request, unless another request has replaced it meanwhile; a read that fails for another reason (descriptors exhausted, an I/O fault) leaves the file, where it used to delete a good one. Temporary files a dead writer left are swept.
- **A mistyped `method` or render option is refused.** A `method` the build does not know built a plain cylinder under a cache key of its own (`tube`, `Tube` and `curvemesh` were three builds of one surface), and an unknown option reaching an export, a difference or a deviation was taken for its default: now a 400 on the mesh and export routes and a failed job on the others. A load that asks for the synapses, or for another transform, than the copy held has is loaded again. A summary's `data_stamp` and `last_modified` are the UTC instants the freshness check reads (an Update used to report its load 7 hours before a plain load did). A location is found in the copy the request names.
- **Smaller:** `SBFSEM_MESH_CACHE_SIZE` sets how many built meshes stay in memory (the deployment guide told operators to raise a constant they could not reach); label searches percent-encode `&`, `#`, `+` and `%`; the signed-in name is escaped into the page; an uploaded neuron is parsed in a worker thread; the API names a single-cell export for its volume too (`Content-Disposition: c943-NeitzInferiorMonkey.swc`: the volume travels with the ID), while the viewer saves every export under a name it builds itself (`c943.swc`) and does so still; `sbfsem-web --open` waits for the port; the kept wireframe builds are locked; `sbfsem.service.dto.__all__` lists every DTO; `bootstrap.sh` closes the library directory like the others; the vendored-libraries location in nginx sets `X-Forwarded-For` itself (a request for a vendored library claiming to come from 127.0.0.1 skipped the login).
- **Deploys:** `redeploy.sh` runs what ground rule 4 names (pytest, ruff on src and tests, and mypy) and refuses to ship from a machine with no `.venv` unless `--skip-tests`; `--warm` is removed (it pre-built a mesh nothing asks for). Tests hold both nginx configs, the generated TLS config, the scripts and every environment variable to the guide, and `tests/unit/test_geometry_version.py` fingerprints the disc-built surfaces of c943 under six settings and the closed-curve surface of a cone cell with three traced outlines under three (counts, area, volume and where each sits: a surface moved whole keeps all but the last), so a change to one of those surfaces fails until `GEOMETRY_VERSION` is bumped (ground rule 12). A cell drawn through a registration or a section correction is not covered.
- Docs: `docs/api.md` gains the saves, locations and build routes, the 401 and 507 statuses and the volume guard's real reach, and says which options only a script reaches; `docs/deployment.md` lists every environment variable the code reads.
- **Removed (nothing reached it):** `_LINK_ORDERS`, `GRADIENT_KINDS`, `MeshJob.created`, a redundant `import re` and `import time`, a dead variable and a dead `getattr` branch.

### The core library after review: encodings, expiry, a round trip that kept nothing, and counts that doubled (2026-10-16)

- **Find and the ID box match labels with `&`, `#`, `%`, `+` or `;` in them.** They went into the query string unescaped, so a search for `R&D` asked for `R`. An apostrophe is doubled as before. Spaces and letters are left alone, so the disk cache's entries for ordinary searches still hit.
- **The lists that grow are asked again after an hour.**
  - These are: label searches, the ID box's label terms, the labeled-structure list the Graffinity start set reads, and the vessel, cone and boundary lists.
  - They were kept on disk for good, so a vessel added or a cell labeled after the first search was not found until the cache was cleared.
  - If Viking cannot be reached the older answer is used, and an offline server answers from whatever it holds.
  - A list of several pages is one moment or the other, never both: if a page cannot be had after the one before it was asked again, the older list is returned whole (it used to join the new first page to the old second).
  - The vessel overlay asks the list too, and is drawn again when a vessel has been added; its in-memory copy named no vessels, so it was served unchanged until the process restarted.
  - A cell's own rows are still kept for good.
- **A Viking error says what Viking answered.** `ODataError` carries the HTTP status and its message names it. A structure that does not exist (404) no longer reads like a gateway timeout (504).
- **Two requests storing one cached answer at once can no longer hand a reader a half-written file.**
- **A damaged stos file costs its section, not the cell.**
  - A count that ran past its numbers, text where a number belongs, or points the triangulation cannot use raised an `IndexError`, `ValueError` or `QhullError`. That failed the load of every cell crossing the section.
  - Such a file is now skipped like any other unreadable section.
  - One NaN point in a transform call no longer unmaps every point of the triangle it lands in.
- **A JSON export read back keeps what each postsynapse is.**
  - Inferred and untagged postsynapses came back as conventional. RC1 c606 lost 649 untagged and 256 of its 262 ribbon postsynapses.
  - The file now records the policy and the partners (`untaggedPsd`, `psdPartners`).
  - Files written before still restore their kinds from the rows.
- **The Network tab counts a synapse once when both of its cells are loaded.** Each cell listed it, so the edge weighed two. The link table names the other end of each StructureLink (`PartnerSynapseID`), and the presynaptic side names the edge.
- **A failed partner-label lookup is logged, and the service asks again** instead of keeping a table with blank labels on the cell.
- **Synapse-to-soma path lengths carry the right synapse.** `synapse_soma_path_length` paired IDs from the synapse table with markers from the node table, which are in different orders. 65 of 184 rows of c1178's ConvPost had another synapse's ID.
- **SWC export.**
  - The soma cutoff is taken over the cell's own annotations. A synapse annotation larger than the soma used to set the cutoff for the whole cell.
  - z is written to four decimals. Two decimals broke the Temporal volume's 75 nm sections.
  - `ANNOTATIONS_STAMP` and the manifest stamp are the UTC instant, whatever label the cached answer was fetched under.
- **The bulk SWC archive stops starting structures after 240 s** (the gateway gives up at 300) and sends what it built.
  - Each structure not reached is a manifest row whose `error` begins `NotAttempted`.
  - The response says so too: `X-Archive-Asked`, `-Written`, `-Failed` and `-Not-Attempted` count the structures, and the viewer's status line says in red that an archive holds only k of n skeletons, how many were not attempted or failed, and that `manifest.csv` names them (SWC of every loaded cell used to read "Exported …zip" for an archive of `NotAttempted` rows, the 200 having replaced the gateway's 504).
  - A failure after the file was written no longer leaves the SWC in the archive beside a manifest row that says it failed.
  - A trailing newline in the file-name pattern is refused.
- **Dendrite-diameter `bin_width` is bounded.** 0.05 to 1000 µm at the route (422 outside), and at most 50,000 bins in the library. A width of 1e-9 once asked for 10^12 rows.
- **Organelle groups (`Mitochondria`, `Nucleolus`, ...) are positioned in the volume frame** like every cell, not from the section mosaic's X/Y, which sits up to 345 µm away on RC1.
- **Every synapse type has a color.** 27 of them drew black, the legend's swatches included (MATLAB's `StructureColor` returns black for any type it has no case for). None shares a color except where MATLAB did (DEVIATIONS.md 5.10).
- **Closed curves.**
  - An outline with a NaN control point builds. It used to raise.
  - The closed-curves overlay splines a curve's cut-outs as it splines the outline.
  - The cone-outline slab is one section thick: 70 nm on RC1 and RC2, not the 90 MATLAB assumes (DEVIATIONS.md 5.11).
  - No surface changes. The meshes of c943 (Original, Voxel remesh orig, Voxel remesh, Wrap, Convolution), of c1178 (Original, Voxel remesh orig, Voxel remesh, Closed curve) and of the disc stand-in hash the same before and after, and this package leaves `GEOMETRY_VERSION` alone (the Closed curve change further up bumps it to 6).
- **Smaller.**
  - A Fine voxel typed under 0.04 µm, which the build raises to 0.04, is recorded as coarsened (`voxel2_coarsened` in `mesh.meta`, and a line in the server log) instead of silently becoming 0.04. No API field carries it, so the viewer does not show it.
  - `volume_to_mesh(resize=)` keeps the mesh's size.
  - A loaded cell's closed curves are read from the Location rows already held, when those rows carry their shapes. That saves one request on a cold load, and c1178, c192 and c2542 come out bit-identical.
  - The correction service is not asked for another volume's sets when a volume has no Viking name.
  - The packaged data readers read once per volume and hand out read-only arrays.
  - shapely 2.1 is required.
  - Removed: the orphan data files `MARCRC1_*.txt` and `VikingMetadata.xml`, `ConeOutline.spline_3d`, `cone_outline_from_wkt`, `NeuronLoader.fetch_nodes`, `BoundarySurface.type_id`, `markers_um` and `meshgrid`, and `IPLBoundaries.thickness`.
  - The live registration's `RegistrationResult` is now `LiveRegistrationResult`.
  - Stale docstrings, the backend guide's Connectivity recipe and its correction-cache key are corrected.

### Render compare draws layers: up to four renderings in one pane, one to six panes, three building at once (2026-10-16)

- **A pane draws up to four layers of the cell together.** A layer is one rendering with its own technique and render options, color, opacity, visibility, surface, wireframe and error map; what a pane carried moves down to it. Each layer has a chip in the pane's header: a dot that hides and shows it (shift-click: only this one; a hollow dot is hidden, and a hidden layer still builds), its short name and, in a pane with several layers, a word for its state. The name opens the layer's editor (technique, Color, α with a Ghost button, show, surface, wire, error, ◀ ▶ for its place in the draw order, Duplicate, Remove, Retry, All options…). The **+** menu adds a render layer (a copy of the layer you were editing, in the next color at α 0.45: an A/B in one step) or the **Annotations** overlay, which replaces the *discs* box (one overlay per pane, drawn once per cell load). The options arrow edits the layer being edited, and the panel's title says which ("Pane 2 · layer 2 — Wrap (cube fit)"); *Copy tuning to other panes* became *Copy tuning to other layers* and reaches the other layers of a pane too.
- **A pane with one layer draws what it drew.** c1178 and c606, plain, with rings, as a wireframe at α 0.5 and as an error map with its rim points, two panes each: 16 canvases of 560 × 420 px against the previous build, 0 differing pixels.
- **Layers are drawn in the order of their chips and stay in it as you orbit** (the earlier layer wins a tie in depth). Three translucent layers dragged round by a real mouse through 378° keep one draw order on c1178 and c606, where without the order it flips; two identical layers show none of the later one's color. Colors come from a palette by slot, not by technique (yellow, sky blue, pink, green: at least 43.9, 14.0 and 12.1 CIEDE2000 apart for 2, 3 and 4 layers under normal, protan, deutan and tritan vision); the first layer keeps its near-black wireframe and another's is its own hue at 45 %. A pane's **⋯** menu has Reset view, Save picture, Maximize (also a double-click on its number: the other panes keep everything and stop drawing) and a Z range that cuts every layer and the annotations.
- **One to six panes, added and taken away at the end.** The panes you keep keep their layers, settings, surfaces and WebGL contexts (a change used to rebuild every pane: the settings carried over, the surfaces and WebGL contexts did not). A toolbar **Error** toggle ticks or clears the error box of every solid layer in every pane (half-ticked when only some have it).
- **Compare works three panes at a time**: a pane builds its layers one after another, a Difference after its sources, and the browser keeps the twelve last meshes it downloaded, so a technique used by several layers or by two panes at once is built and downloaded once (a copy of a layer costs no job, three different layers cost three) and going back to a technique is instant. Stop on a pane's card stops all its layers. A failed layer keeps a red chip, with the server's message in its tooltip, when another layer's progress card takes the banner's place (Retry is in its editor), and the summary line names the layer in a pane with several ("pane 2 layer 3 building").

### The error inspector and the Section view as modules, and a difference across two copies of a cell (2026-10-16)

- **A difference can hold mesh B to another copy of the cell (API; the viewer follows).** `POST .../mesh-diff-job` takes `copy_b`, the `copy_tag` mesh B is built from and measured against (mesh A's copy is the request's `?copy=`, as everywhere): a surface before a setting that moves the annotations, held to the surface after it. Each mesh is measured against the annotations of its own copy; the job's key and the cached difference's name both copies, so loading either one again retires what was measured against it and nothing else; the result says `copy_a` and `copy_b`. A copy that is not held is a 404, and the blocking `mesh-diff` refuses a `copy_b`. `api.deviationJob` and `api.diffJob` take a per-call `copy` (and `copyB`), for a layer that is not on the copy the tab loaded last.
- Two more browser modules, not wired to a screen yet. `errorinspector.js` is the content of the error drawer: a bias bar per layer, the area-weighted histogram with a threshold handle (drag, click or arrow keys; it reports the threshold in µm and its percentile), the error along Z, the worst places, the annotations (sortable, with a minimum-area filter), the annotations by radius (edges 0.25, 0.5 and 1.5 µm, yours to change; the classes add up to the server's totals) and, with two layers, which one fits each annotation better. Every Location ID carries its volume. `slice.js` is the Section view: one cut through the cell on a canvas with its own pan and zoom, with the contour of each render (by the error ramp when it is painted), the annotation discs and outlines of the section, and how far each annotation's rim lies from the contour in that plane (positive where the render is fatter than the annotation, negative where it stops short). Its keys act only while the canvas has the keyboard: Up and Down the next and previous annotated section, Left and Right one section, Page Up and Page Down ten, Home and End the first and last. Which side of the contour a rim point is on is a signed count over the cut's segments (each runs with the solid on its left), as the server's `enclosed_points` counts, and not a parity: the Original and the other assembled pathways are unions of interpenetrating closed pieces, and a point inside two of them has an even number of crossings to its right. On Inferior c1178's Voxel remesh every one of the 627 annotated sections cuts into closed loops (2,464, none open) and the section puts 45,730 of the 45,732 rim points the server displays on the side the server's 3-D test puts them; the shares of a rim the render encloses differ by a median of 0.03. On its Original, which is open, 45,343 of the same points (99.15 %) agree, where the even-odd rule agreed on 37,402 (81.8 %); the 389 that differ are almost all (344) points where the answer depends on the direction of the ray, an open end's signature. `tools/check_inspector.py` draws both in headless Chrome on the real result.

### Render compare's options panel and the viewer's cell list, after review (2026-10-16)

- **The options panel can be reached and used from the keyboard.** Tabbing through the panes' headers no longer moves the panel to the pane Tab is in (or closes it on a Difference): only a click on a header, picking a technique, or an arrow moves it. Enter or Space on a pane's arrow opens the panel and moves focus to its first control; Esc or the close button closes it and puts focus back on that arrow. Clicking another pane's arrow while the panel is open moves it instead of closing it. A panel hidden because its pane became a Difference, or because lowering the pane count removed it, stays closed until an arrow opens it.
- **A Voxel size you pick is kept, 0.05 µm included.** Compare no longer replaces an explicit 0.05 on a Closed curve or Hybrid pane with the 0.25 µm a traced cell is seeded to, and Use 3D render settings / Use this cell's settings keep the raster they bring when the technique they bring shows one. Changing a pane's Method to Closed curve or Hybrid seeds the raster at once (the box and the cost chip show what Compare will build). Reset to technique defaults and picking the technique again hand the choice back to the cell, and a raster seeded for one cell goes back to the technique's own when the next cell has no outlines.
- **Copy tuning copies only the knobs both panes use.** It used to overwrite a Wrap pane's Cube size, Ring detail and Blend, or a Closed curve pane's Voxel size, with the source's hidden defaults.
- **The cost chip prices Closed curve by its raster**: a raster that was not timed (the 0.25 µm and 1 µm a traced cell is seeded to) is the 0.05 µm rate scaled by (0.05 / pixel)². c1178 at 0.25 µm read ⚠ 41 s and now reads ≈ 2 s (measured 0.7 s locally); the 3D render's chip is corrected the same way. An empty Closed curve or Hybrid build no longer advises picking Closed curve or Hybrid.
- **The cell's loading points no longer stay on screen** after a build that was given up for a surface the browser already held, nor after the cell is unloaded.
- **Undo of an unload brings the cell back from the surfaces the browser kept** instead of downloading them again (c1178: 0.34 s instead of 1.87 s; Unload all then Undo of c1178 and c21768: 0.60 s instead of 3.65 s, no mesh request). They sit in a bounded cache (about 200 MB, least recently used first) and go when the cell is loaded again as other data, when Open replaces the workspace, on Rebuild all renders, and when the server is redeployed or restarted.
- **A load, Update from Viking, Refresh all or a Registration choice no longer rebuilds the cell list under a dropdown, slider or box you are using** in a cell panel (the dropdown that asked for a Registration load is rebuilt, so its section shows the new numbers). Enter in the Save dialog saves once (a held or doubled Enter wrote the document twice and one request failed); each save writes through a temporary file of its own; Open and Create folder run once at a time, and a second Open during a workspace's load is a real request, not a repeat.
- Right-click Analysis > Connectivity opens on the volume of the cell you clicked; Stratification redraws when you open it with other cells or data, and its tiles show whole numbers. A 2D view saved in a session or an undo step comes back with its 2D box ticked; undoing a boundary or vessel sheet reaches the stored session at once. The /open link notice reads "About the link you followed: …". A failed closed-curve export hints at the finest pixel that fits, not at the voxel limit. `tools/check_app.py` is the browser check of the glue in `app.js`.

### Render compare has every render option and the 3D render's technique list (2026-10-16)

- **Every technique pane carries the full set of render options.** The one number box per technique is gone. A pane's arrow (▲) opens a panel that rises from the toolbar over the panes (nothing behind it is resized) for the focused pane, named in its title and marked by an accent on its number. It holds all 25 geometry controls the 3D render panel has, built by the same code from the same schema: the same labels, help, ranges, steps, defaults and rules for which ones show or grey out. Beside them a build-time estimate and a **More** menu: MeshLab, Order, Wrap's Reject σ and Refits, and six bridges (use the 3D render's settings, use the cell's, send the pane's to the 3D render, copy its tuning to the other panes where they use it, reset to the technique's defaults, save as my technique defaults). Clip IPL is not offered (only the 3D render applies it, and a clipped mesh cannot be measured against). Typing rebuilds nothing: the pane is marked out of date and Compare rebuilds the panes that are.
- **The technique list is the 3D render's**: Voxel remesh, Voxel remesh orig, Convolution surface, Ultraliser, Original (MATLAB), Adaptive + Taubin, Wrap, Tube, **Closed curve volume**, **Hybrid** and Voxel remesh + MeshLab isotropic, quadric and Poisson (greyed out with the reason on a server without pymeshlab), then Custom… and Difference. A pane's name always follows its options. Closed curve and Hybrid compare now: a pane whose Voxel size is still the 0.05 µm default is given the raster the cell wants (0.25 µm, 1 µm for vessels) when you press Compare, and the box shows it.
- **Pane 1 is Voxel remesh**, the app's default. Tube no longer sends `smooth_iterations=0`: it shares the 3D render's cached mesh instead of building the same surface twice. A pane starts from your saved technique defaults, and panes keep their settings when you change the number of panes (the surfaces are not kept: press Compare).
- **Which knob acts is held to measurements** (c1178, one pair of builds per change; `tools/measure_knob_matrix.py` and `tests/unit/test_knob_matrix.py` check the schema's show and grey-out rules against 17 rows). Ultraliser greys Passes and Order (identical surfaces); Wrap shows Envelope σ (306,938 against 322,690 faces at 0.5 and 1.5); a Tube is smoothed under every pathway except Original (up to 5.2 µm between 0 and 2 passes under Adaptive + Taubin), so Passes is greyed for it only under Original; the closed-curve method reads the voxel size alone, so the pathway, its knobs, Order, Passes and Decimate grey out under it whichever pathway is selected. The schema's inert rule is now a list of rules with several conditions. An option the technique ignores no longer counts as a difference: re-picking a technique, Defaults and Apply say "Those cells already use these settings" instead of rebuilding an identical surface. Envelope σ's, Tie gaps' and Ring detail's help name every pathway that shows them.

### Renderer fixes: Render compare panes no longer evict the main viewport, Undo restores the Display panel, and the colorbar shows the bands (2026-10-15)

- **Changing Render compare's pane count no longer costs the main 3D viewport its WebGL context.** `Renderer3D.dispose()` freed nothing that mattered: 20 pane rebuilds created 105 contexts, tripped Chrome's limit of 16 live ones 89 times and lost the main viewport's for good. It now takes the listeners off, frees every layer's geometries, materials and textures and ends the context itself: the same 20 rebuilds leave 5 contexts alive (the page's own). Renderers out of sight draw nothing: with the Render tab open the four hidden Compare panes drew 240 of 300 frames a second, now none.
- **Undo and Redo put back everything the Display & context panel turned on.** `DisplayPanel.restore` only switched things on, so undoing a crop, Hold, a volume shift or a boundary or vessel sheet left it as it was; undoing or redoing a Hide above/below left the old Z range.
- **The colorbar shows the bands the surface is painted in** (with Levels at 64 or fewer, that many flat blocks); opening the gradient editor no longer swaps the cells' exact map for its 9-stop sample; depth colors are 13 to 16 times faster (800,000 vertices: 35 ms to 2.2 ms), the same colors to the last bit.
- Smaller: blank Az, El and axis-limit boxes keep the current value instead of reading as 0; a hidden cell hides its selection highlight; the points layer follows a cell's visibility, offset and Z range; the Display panel's standing paragraphs are deferred help. New for layered compare views (additive, defaults unchanged; a main-viewer canvas of c1178 is byte-identical before and after in both themes): `setVertexColors` recolors a surface in place (about 1 ms against 43 ms for a rebuild at 405,000 faces), `setLayerOrder`, `setLines`, per-ring colors for `setDiscs`, `setPaused`; `tools/check_renderer.py` is the scripted browser check.

### The compare view's engine room: an exact sign for a difference, area statistics, and the error paint and contour code (2026-10-15)

- **A difference can be signed by enclosure (API; the viewer follows).** `mesh_difference` and `POST .../mesh-diff-job` take `sign`: `normal` (the default, every number as before: B's outward normal at the nearest surface sample) or `enclosure` (negative where B's solid encloses the vertex, positive where it does not; the magnitudes are identical). The normal's sign is not reliable where the nearest sample lies on a piece buried inside B, which the Original pathway has: against the Original the two signs differ on 22.4 % of the Voxel remesh's vertices of c21768, 11.6 % on c1178 and 6.1 % on c606. On 200,000 vertices the enclosure test takes 3.7 to 24 s (c21768 is the slow one, see the next bullet) and obeys the kernel memory budget. `both: true` also measures B against A (about twice the cost). The result gains `stats_area` (mean |d|, RMS, 95th and 98th percentile, max, mean signed, each vertex weighted by the area it stands for: c606 mean |d| 0.223 µm by vertex, 0.343 by area), `sign_by`, `mesh_id_b` and `n_vertices_b`; the old fields keep their numbers.
- **The enclosure sign of an open reference is measured against its winding number, and a fan that would be a sheet that is not there is not believed.** The Original pathway is open (3,282 boundary edges on c1178, 3,028 on c21768, 17,098 on c606), and the plain upward ray count changes the side of 0.2 to 2.3 % of a Voxel remesh's vertices with the ray direction. One fan over every open piece made the sign the same from every direction but was not shown to be right, and on c21768 it is not: one thin open slot (1,642 edges, 382 µm round around 43 µm²) got a 1,563 µm² sheet (38 % of the surface), and 1,347 vertices were put inside B that B's generalized winding number (an independent solid-angle sum, inside above one half) puts outside. A fan is now believed only over a round piece (4πA/L² of at least 0.25; 1,911 of 1,912 pieces on the three cells are 0.35 or more, the slot 0.13). The vertices a fan of any other piece could reach are placed by the winding number itself, worked out exactly. Where the winding number is confident (under 0.2 or over 0.8) the sign is wrong on 0, 0.0005 and 0.0005 % of the 200,000 vertices of c1178, c606 and c21768, against 0.074, 0.091 and 0.789 % for the bare upward count and 0, 0.0005 and 0.67 % for one fan over every piece. It is the same along +z, +x, +y and −z except for one vertex that lies 0.03 nm from B's surface. Where the winding number is itself between 0.2 and 0.8 (12 vertices examined on c606, 890 on c21768) an open surface does not say which side a vertex is on, and the sign there is a convention. The inside share of c21768's Voxel remesh is 4.97 % (5.63 % with one fan per piece, 5.80 % bare). Cells whose open pieces are all round (c1178, c606) cost what they did; c21768 takes 24 s against 10 s at load 13 to 15 (+759 MB against +537). Every |d|, `sign="normal"` and `enclosed_points` are bit-identical. The job result gains `sign_overruled` and `sign_overruled_b`: the vertices the winding number put on the other side from the capped count (1,380 on c21768, 0 on the others).
- Two pure browser modules, not wired to a screen yet: `errorpaint.js` (the error and signed ramps, byte-identical to compare's; the lateral and axial split; thresholds; area statistics and histograms) and `levelset.js` (a surface's contour at a section, and the zero line of a signed field).
- **`sectionContour` has the outline at every cap on a section's plane, not only the surface's lowest.** A cell with a second piece, or a branch that begins above the lowest section, has bottom caps at other heights, and each gave an empty outline (two closed prisms, z 0..2 and 5..7: 0 segments at z = 5). At a level that is the height of a vertex it now takes the union of the two rules, a segment both find kept once (compared by position, so a rim repeated along a seam is not drawn twice). Between vertex heights it is `sliceContour`, segment for segment.
- A field of zeros against a scale of 0 stays the palest gray with a threshold of 0 (`thresholdColors`; two identical renderings used to paint worst red).

### Viewer fixes from the 2026-10-15 audit (2026-10-16)

- **A failed export is said.** Every export is fetched first and saved when it arrives; when the server refuses (a Closed curve raster over its voxel limit, a surface the clip left empty, a gateway timeout) nothing is saved and the status line says why in red, with the finest Pixel size that fits. `/export/{obj,stl,ply,dae,glb}` and `/mesh.glb` take `clip_ipl`, `keep_above` and `clip_z` as the mesh route does, so a cell clipped to its ON or OFF arbors is no longer exported whole; the Analyses card offers PLY like the menu. SWC of every loaded cell draws each cell as this tab draws it (separate archives per Registration or correction choice, pieces over 200 cells).
- **Every way of loading cells is one loader.** Display > Hold was ignored by every batch load (the loader shadowed the Display panel with a variable of its own). **Show them** loads as a typed list does (an attached render is kept; a cell traced with closed curves starts Hybrid or Closed curve), loading an ID that is already loaded keeps its render and display settings, and the load strip counts cells by volume and ID.
- **Cells leave the browser completely, and a surface is keyed like the server's.** Unloading a cell dropped its annotations but kept its surfaces in the browser for good, and a reload could be served the old one; the surface cache is keyed on the cell's copy and annotation stamp as well as the render options, and every exit goes through one function. Pressing Apply again while the first build runs retires the older draw (on c1178 the older Cylinder build used to land over the newer Tube).
- **Switching volume is one function** (the select, an /open link, Undo, a restored session, Import): a link or undo that changed volume left the old volume's boundary sheets and vessels on screen. Find results are cleared when the volume changes and load into the volume that was searched. Undoing a switch of Viking's current section transforms or section correction loads the cell under the earlier choice; Ctrl/Cmd+Z works while a checkbox, slider or dropdown has the focus.
- **Show Last Modified asks Viking** (it answered from a cache that never expires, 7 h late). The Morphology card and the Skeleton check follow the cell's copy (c1178's cable length is 1072.9 µm with the correction off and 895.6 with the curve fit, and showed one of them after switching). Update, Refresh all and a Registration click no longer tick a cell you unticked; "Refreshed N" and "Unloaded N" count only what worked. The Analyses tab and the Annotations table rebuild when another cell loads or its Registration changes; right-click Analysis acts on the cell clicked. Enter confirms the Save, Open and Video dialogs. Dendrite-diameter bars sit at their distance from the soma. A long help (the Pathway help is 2,862 characters) opens in two to four columns and stays on screen.
- **Removed (nothing reached it):** the auto-update switch and pending-cells machinery, refreshScene, `renderer.volumeScale`, `escapeHtml`, dead exports and about a dozen unused CSS blocks.

### Position shift: where each annotation was and where it is drawn (2026-10-15)

- **A new layer, off by default, in the cell panel's Position shift section and in Render compare.** It draws an arrow from where each annotation was to where it is drawn, so the section correction's moves (tenths of a micrometer, invisible in a surface) can be read. It adds a layer and changes no geometry, mesh key, `GEOMETRY_VERSION` or default. The pair is a select, **Between**: *Section correction* (where the volume's current transforms put it, then where Viking's correction puts it; the default), *Current transforms* (stored, then registered) or *Both*; a pair that was not applied or moved nothing is grayed with the reason, and the next one that can be shown stands in.
- **Arrows at annotations only, on purpose**: on c1178 a shift predicted from same-section neighbors within 3, 10 or 30 µm explains less variance than zero does, so a drawn field would show structure that is not there. Each head is on the annotation as drawn (for Section correction and Both); only the tail is exaggerated (Auto: 2.5 % of the cell's diagonal over the 95th percentile, ×13 on c1178; 1 to 100, Auto returns to it). An arrow whose true shift is already longer than 10 % of the diagonal is drawn at true length (RC2 c5597, 5598 and 5599 each carry one 158 to 160 µm correction on section 383). **Original rings** draws the annotation where it was (a closed curve's traced outline, moved the same way).
- **Every section or one slice.** *One slice at a time* shows the section and 5 either side (settable) with a plane; `[` `]` and Up/Down step one section, Shift or PageUp/PageDown ten, Home/End the first and last section with a shift. Up/Down are the slice's only while no annotation is selected (otherwise the walk along links, and the slice follows the annotation or second marker). A key step moves no camera, adds no undo step and writes nothing. A per-section chart, chips for the sections where annotations moved together (c1178 section 939: 6, mean −0.62, +0.65 µm), *Look down Z* and *Y down* (a new view; not checked against Viking's orientation).
- **A chip over the viewport** (`Shifts · ×13 · section 939 (84.51 µm) ±5 · 53 shown`, stepper, Off; with cells of two volumes each is named with its volume), a `shift 0.14 µm (+0.12, −0.08)` field on the pick readout, magnitude, direction or cell color, and *Through the surface* and Opacity. The layer is never picked and never in the scene's bounds (only Reset view re-frames); it follows the cell's visibility, volume offset, Z range, Flip Z and the orthographic camera, is saved with the cell, copied by Apply to, and undoable.
- **Render compare**: a *shift* box on every pane (Difference panes too) and one strip for the settings they share, one slice for all panes, keys on any pane step all; Compare again after a Registration change and the arrows follow the new copy.
- **The data behind it.** `/nodes` rows gain `live_shift_um`, how far the volume's current section transforms moved the annotation (um, rounded to a picometre, `null` when it did not move), beside `shift_um`. One copy of a cell now gives an annotation's three positions: stored = `xyz_um − live_shift_um − shift_um`, registered (where Viking draws it, and what Goto Location takes) = `xyz_um − shift_um`, corrected = `xyz_um`; both are `null` for a cell loaded with transform `None`, whose positions are raw pixels. The comment on `shift_um` called `xyz_um` minus it Viking's stored position; it is the registered one whenever the transforms moved the annotation too. On c1178 the identity holds to 3e-14 µm; 56 rows have `live_shift_um`; `/nodes` grows 2 kB gzipped.
- **`GET /api/neurons/{source}/{id}/shift-summary?pair=correction|transforms|both`** (honors `?copy=`): per pair how many annotations moved and by how much, the sideways step along the links between sections at each stage and how many links the pair shortened, lengthened or left within 5 nm, and the sections whose annotations moved as one (a stos edit, not a per-annotation correction). c1178: 2,428 links, median step 0.237 to 0.182 µm, over 1.5 µm 116 to 71, 65 % shrank and 29 % grew; 18 coherent sections, led by 939, 938, 1085, 940 and 937 (939: six annotations, mean −0.62, +0.65 µm). `sbfsem.analysis.shifts` holds the arithmetic; `tools/section_corrections.py` imports its `steps()` back and prints the same numbers.
- The Current transforms pair moves things by hundredths (c1178: at most 0.21 µm), so switching to it lowers "Only shifts above" until it shows something, and switching back gives yours back (within the page session). For that pair the arrow head is where Viking draws the annotation, which differs from the ring on screen by the section correction. The user guide's key table no longer lists the w a s d and q e pan keys, which do not exist (q and e roll).

### Dropdown lists drawn inside the page, for virtual machines (2026-10-15)

- **A new setting, In-page dropdowns (Display & context), draws every dropdown's list inside the page instead of in the browser's own popup window.** Reported from Chrome in a Windows 11 ARM64 guest under Parallels on a Mac: on Windows and Linux, Chrome draws a select's list as a separate window, which did not always draw there and could not be clicked. The dropdown itself is untouched (still the browser's control, still the element that has focus, with the value and events every part of the viewer already uses); only the list that opens from it is replaced, so all 31 dropdowns in the page, the ones the viewer builds later (technique and Difference panes in Render compare, a cell's finish, wireframe fit, synapse shape and correction) and any added after load behave as before. It is on by default in Chrome, Edge and other Chromium browsers on Windows, Linux and ChromeOS with a mouse or pen, and off on macOS, on touch screens (which keep the system list), in Firefox and in Safari; the box overrides that, is remembered in this browser, and is hidden where the browser is not Chromium. A page opened over plain http (a dev server reached by IP from the VM) has no `userAgentData`, so the browser is told from its user-agent string instead. If building the list fails, the browser's own list opens.
- Keys and clicks follow the browser's own. Space, Enter, F4 and Alt+Up/Down open the list; the arrows alone still step the value on Windows. In the list: arrows, Home, End, Page Up/Down, type-ahead, Enter, Space or Tab pick, and Esc closes only the list (also inside the Record a video dialog). A pick fires `input` then `change` once, as the browser's list does. Option descriptions (the surface finishes) show in the help panel; group headings, disabled and hidden options work; the list opens upward from the bottom toolbar, scrolls past 360 px, redraws when the options change under it, and closes when the dropdown moves or disappears, on a wheel over the page behind it, or a window resize. A click on empty space or the 3D view only closes it (it does not pick a cell), and the More menu stays open while a dropdown inside it is used.
- Tested: `tests/js/test_selectpicker.mjs` (the pure logic, run by pytest) and `tools/check_dropdowns.py` (real input in headless Chrome, against a running server). A headless run cannot see the browser's own popup, so whether this fixes the Parallels fault is for that machine to say; the user guide has "Dropdown lists in a virtual machine" with the setting and an ordered list of things to try, including a 30-second test of the cause. `appearance: base-select` was measured and turned down (docs/context/rejected-ideas.md).

### One declaration of every render option; the 3D render panel and technique pickers are built from it (2026-10-15)

- **Exports follow the closed-curve raster on screen.** `/export/{obj,stl,ply,dae,glb}` and `/mesh.glb` never took `pixel_size_um`, so a Closed curve or Hybrid cell shown at 0.25 µm was exported at the 0.05 µm default: another mesh, five to twenty times larger (c90000's closed-curve volume is 3,856 faces on screen and was 78,064 in the file; c1178 Hybrid is 304,480 faces at 0.25 µm and was 1,449,720, 24 s to build against 8 s). The routes now take it (same bound as the mesh route, default unchanged) and the viewer sends it. A build that cannot run (the raster over its voxel limit) is a 400 with the reason on every export route, as on the mesh route, not a bare 500.
- **`smooth_iterations` has one range, 0 to 50, on every route.** It was unbounded on `/mesh` and `/mesh-job`, 0 to 50 on exports and 0 to 10 on the diff, deviation and render-prefs bodies. The viewer's control stays 0 to 10.
- **Every render option is declared once** in `src/sbfsem/service/render_schema.py` (default, range, label, help, panel slot, and when it shows or greys out). The browser's copy (`render-schema.js`) is generated from it, and `tests/unit/test_render_schema.py` introspects the four hand-written server declarations against it, naming the knob and the declaration on any disagreement. CLAUDE.md gets ground rule 13.
- **The 3D render panel's 26 controls are generated from the schema** (`renderform.js`), with the same ids, labels, help, ranges, steps and defaults as before: all 112 method × pathway × MeshLab states and 48 screenshots are identical to the hand-written panel. Nine controls (Tie gaps, Fine voxel, Face cap, Junction fillet, Kernel R/d and the four Ultraliser knobs) never told Apply that they had been edited; they now do. Clear startup default no longer leaves stale knobs showing.
- **One list of thirteen techniques** feeds the bottom-bar picker and `sbfsem-measure --technique`. The picker gains Voxel remesh + MeshLab isotropic, quadric and Poisson (greyed out with the reason on a server without pymeshlab), and names the MeshLab mode: Voxel remesh with the panel's MeshLab mode on reads "Voxel remesh + MeshLab quadric" instead of "Voxel remesh" (in the list; the closed picker is narrow, so hover shows the full name). `sbfsem-measure` gains `voxel2_iso`, `voxel2_qem` and `voxel2_poisson`; the ten old names mean what they did (pinned by test). Render compare's panes do not use the shared list yet.

### The error kernel is exact and 2 to 40 times faster, and an error map says how its error arises (2026-10-15)

- **The distances behind an error map are faster on every cell measured, and identical to the last bit.** One kernel, `nearest_annotation`, now measures both the error map and the numbers in the legend, so the picture and the numbers are still the same distances. The discs are split by radius into classes, each with its own k-d tree and a certificate sized to its own largest radius (a few wide discs spoiled the single certificate for every point), and the closed-curve outlines start from the disc distance already found instead of the nearest outline vertex (median starting bound on c1178: 43.2 µm, now 0.31 µm). On a 200,000-vertex Voxel remesh the error map of RC1 c606 takes 4.3 s instead of 160 s, Inferior c1178 10.2 s instead of 412 s, RC2 c74420 3.5 s instead of 101 s, Inferior c19698 4.1 s instead of 21 s, RPC1 c2628 53 s instead of 93 s (3,978 outlines: 710 million exact point-edge pairs remain); the legend's annotation deviation takes 2 to 13 times less. Checked against the exhaustive loop in the tests, and against the previous implementation on those five cells: every distance, rim distance and legend number identical, max difference 0.0.
- **The error map needs more memory than before**, because it now also tests which side of the surface each rim point is on and summarizes the error: its peak above an idle process went from 329 to 672 MB on c19698, 704 to 786 MB on c1178 and 753 to 1,015 MB on c2628 (down on c606 and c74420). The hidden-surface and rim-side tests are bounded in memory like the distance kernels, so testing 49,562 rim points of c2628 takes +503 MB, not +1,287. The synchronous `POST .../mesh-deviation` shares the cached map and pays for the same extras (a few seconds on a large cell).
- **Polling a finished job stalls the server far less.** The final poll of a job ran FastAPI's `jsonable_encoder` over every number of its result in the event loop: 3.3 s for a 200,000-vertex mesh (14.5 MB) and 0.64 s for an error map, during which a health check waited 6.5 s. The body is now built in the endpoint's thread and is byte for byte the same: 0.60 s and 0.21 s, and a health check waits 1.1 s. A non-finite number in a result becomes `null`, as on every other route.
- **An error map says how its error arises (API; the viewer follows).** The result of `POST .../mesh-deviation-job` gains, additively and optionally: each vertex's gap along Z (`axial_um`; the sideways part is `sqrt(vertex_um² − axial_um²)`), which side of the render each displayed rim point is on (`rim_enclosed` and `bias`: the render is fatter where it encloses a rim point and short where it does not; a surface has no side because a disc is flat), the surface's error by area (`surface`: mean, percentiles, a histogram, and the floor a perfect render still shows between sections), a row per annotation with its Location ID and section (`annotations`), the error along Z (`z_profile`) and the places that carry the most excess volume (`spots`). About 4 to 5 MB for a 200,000-vertex mesh. Nothing that was there changes. On the Voxel remesh of the five cells the area-weighted surface mean is within 1 % of the legend's sampled `surface_um`; on a tube render, whose vertices lie on the annotations, it is lower (it is the mean of the painted field).
- `/api/mesh-jobs/{id}` progress: the disc stage counts passes, and the new stages are "rims: which side of the surface" and "summarizing the error".

### Closed curve fills its outlines faster, with the same pixels (2026-10-16)

- **A traced cell builds several times faster.** Nearly all of a traced
  cell's Closed curve build went into filling outlines: scikit-image tests
  every pixel of an outline's window against every edge, and registered
  outlines carry ~300 points each. Outlines are now filled row by row from
  where their edges cross each row, with scikit-image's own test evaluated
  only next to those crossings. Small rings, such as a disc-traced cell's
  circles, stay with scikit-image, which is quicker for them. RPC1 c2628 at
  0.05 µm (`sbfsem-measure`, old and new alternating on this Mac): 41.3 →
  7.0 s and 37.6 → 10.5 s, with the same 27 bodies, 3,409,540 faces, peak
  memory and deviations. Filling alone: c2628 0.05 µm 25.5 → 1.9 s, 0.1 µm
  7.1 → 1.0 s; RC1 c410 0.1 µm 1.1 → 0.6 s; Inferior c16137 0.25 µm 0.67 →
  0.61 s.
- **Not one pixel changes**, so no stored surface does. The rasters of those
  four builds hash identical before and after. The new fill matches
  `skimage.draw.polygon` on 3,600 random polygons in the tests (convex,
  concave, self-touching, sub-pixel, vertices on and within 1e-12 of pixel
  centers, edges along pixel rows, partly off the grid) and on all 19,026
  rings of those four builds, the small ones too when forced through it.

### Closed curve keeps its raster only where the outlines are (2026-10-15)

- **A wide cell fits a fine pixel.** The closed-curve raster was one array
  over the cell's whole bounding box, 300 million voxels at most, so Inferior
  c16137 (discs spread over 128 × 176 µm) fitted only 0.184 µm, and its
  processes under two pixels across were smoothed away: 38 bodies, 0.086 µm
  of the annotations unreached on average. The raster is now kept in 32 × 32
  pixel tiles under the outlines and contoured in blocks where they are:
  c16137 is **one body** at 0.1 µm (0.063 µm unreached, 95th percentile
  0.136 µm; 2.6 s, 348 MB) and at the 0.05 µm default (0.055 / 0.135 µm;
  7.1 s, 542 MB), where its box would be 4.0 billion voxels and its tiles are
  7.6 million. RC1 c410 now renders at 0.05 µm instead of being coarsened to
  0.062 µm.
- **Nothing that rendered before changes.** The pixels, and the mesh's vertex
  and face arrays, are the whole box's bit for bit (tested on the cone
  fixture, synthetic stacks with small tiles and blocks, and RPC1 c2628 at 0.1
  and 0.05 µm, RC1 c410 at 0.1 µm, c16137 at 0.25 and 0.184 µm), so no stored
  surface changes. The same pixel, before → after (this Mac, old and new code
  alternating): c16137 at 0.184 µm 6.6 → 1.1 s and 2,723 → 258 MB; c410 at
  0.062 µm 13.0 → 7.9 s and 2,895 → 523 MB; c2628 at 0.05 µm 42.5 → 38.5 s
  and 2,018 → 1,158 MB.
- **A limit on the surface instead of the box.** The box used to bound the
  mesh too; tiles do not. A raster with more than 3 million exposed voxel
  faces (1.4 to 1.9 triangles each) is refused before marching cubes, naming
  the finest pixel that fits, and the page coarsens to it as it does for the
  voxel limit (c410 at 0.025 µm → 0.027 µm, 37 s). RPC1 c2628's finest pixel
  moves from 0.042 to 0.044 µm: 4.15 million triangles at 1,375 MB, where
  0.042 µm as a box was 4.46 million at 2,797 MB.
- The job gate counts 50 bytes per allocated raster voxel (measured 32 to
  49), and at most 2.1 GB for a closed-curve build.

### Closed curve renders a cell traced with discs (2026-10-15)

- **Closed curve no longer fails on a disc-traced cell.** Inferior c16137
  (1,933 discs, no closed curves) came back "the build produced an empty mesh
  (Closed curve needs traced outlines)". A cell with no traced outline now has
  its discs stand in: each disc is its circle, at its center and radius, in its
  own section; each link between discs on different sections also draws, on
  every section it crosses, the stretch of the process within one section of
  that plane, so a dendrite that moves sideways more than its own width from
  one section to the next stays whole. Nothing is drawn above or below the
  first and last disc. Cells with any traced outline, and Hybrid, render
  exactly as before; no stored surface changes (DEVIATIONS §5.9).
- **Measured on c16137** at 0.183 µm, the finest raster its 128 × 176 µm box
  fits (the app coarsens the 0.05 µm default to it by itself): annotations
  0.08 µm unreached on average, 95th percentile 0.14 µm, max 1.4 µm, 46
  bodies, 20 s. Circles alone were 0.49 µm unreached in 133 bodies. Viking
  holds the cell in 7 pieces; most other breaks are processes under about two
  pixels across, which the closed-curve smoothing removes (3 bodies at 0.1 µm,
  three times the server's voxel limit). Voxel remesh stays the faithful view
  of a disc-traced cell: 1 body, 0.14 µm mean deviation.
- **Outlines rasterize on their own window, not the whole section**: the same
  pixels (tested), and c16137's 5,812 outlines take 1 s instead of 60 s.

### Render compare: error maps and differences are jobs with progress, and cannot time out (2026-10-15)

- **The 504 on a MeshLab pane is fixed.** Cause, from the production log: a
  pane's technique had been changed after Compare and *error* ticked without
  pressing Compare, so the browser asked the server to measure a mesh nobody
  had built. The server built it (c1178 through MeshLab isotropic: about 115
  CPU-seconds in MeshLab alone) and then ran the distance kernels, about 290
  CPU-seconds in all, inside one request; nginx answered 504 after five
  minutes and the pane threw away its good surface. Now an error map and a
  Difference are jobs on the same queue as renders (`POST .../mesh-deviation-job`
  and `.../mesh-diff-job`, polled on `/api/mesh-jobs/{id}`), so no request waits
  on them. The old blocking routes remain for the API.
- **Each pane shows what it is doing.** A progress card with the stage and its
  count (`contouring 1,609 of 2,512`, `MeshLab remesh`, `vertices: distance to
  outlines 14 of 130`), elapsed seconds, and Stop; "no answer for N s,
  retrying" while the server is unreachable. A failure is a persistent red
  banner with the server's message, the stage it failed in, Retry and
  Dismiss, and the surface stays on screen (a failed measurement used to delete
  it). Compare becomes **Stop all** while anything runs, and the toolbar reads
  "3 of 6 panes ready, pane 4 measuring, 41 s".
- **A pane measures only the mesh it holds.** Changing a technique or a knob
  marks the pane *out of date*; ticking *error* on it rebuilds it first through
  a mesh job ("Settings changed, rebuilding this pane") and then measures.
  Compare rebuilds only the panes that are not current.
- **The distance kernels cannot run the server out of memory.** They tested
  blocks of 20,000 points against every edge or disc at once: 1.7 GB against
  c1178's longest outline, about 8 GB for the disc fallback on RC1 c606, and
  the deviation of a 200,000-vertex mesh passed 6.5 GB. The block now follows
  a 192 MB budget; the distances are bit-identical (tested at a one-byte and a
  whole-stack budget, and the fallback is spied on to be sure it runs).
- Two requests for one mesh build it once, and one failure is reported to
  everyone waiting (they used to build it again, one after another).
  Measurements are cached per copy of the cell. A MeshLab render weighs 600 MB
  more at the memory gate, a measurement 1,500 MB, and the MeshLab ceiling is
  1,800 s (`SBFSEM_MESHLAB_TIMEOUT_S`) now that nothing waits on it.
- `/api/health` `builds.by_kind` counts queued and running jobs per kind, and
  the journal logs every finished job with its kind, cell, settings, duration
  and last stage (until now it had no durations).
- **The main viewer's renders poll through the same code.** Faster first
  answer (150 ms, then 1 s), the load strip says "no answer from the server
  for N s, retrying" instead of freezing for up to a minute, and a cell
  unloaded during a re-submit is not built.
- Found by an adversarial review of this change and fixed with it: Dismiss on a
  failure banner did nothing, Stop was ignored during the annotation fetch after
  a build, re-ticking *error* while a cancelled task was queued did nothing, the
  banner clipped at five or six panes below 1400 px, a double click on Compare
  landed on Stop all, and unloading the cell mid-Compare showed red failures
  for the user's own action.
- **The front end's tests now run with the rest.** 63 node tests
  (`tests/js`) pin the polling and the compare state machine, and
  `tests/unit/test_js.py` runs them in `pytest -q tests`, which `redeploy.sh`
  gates on; until now no gate ran them.

### Stop a batch load from the load strip (2026-10-15)

- **Stop**, on the strip over the viewport, ends a load (typed IDs, a link
  from Viking, a restored session) at once: no further cells start, and
  every cell of the load not yet drawn is dropped from the list, its server
  copy unloaded and its queued build cancelled. Cells already on screen stay.
  A build already running on the server cannot be interrupted; it finishes
  and its surface is cached. Asked for in #ai-requests on 2026-10-14. Tested
  on a 21-cell Inferior load: Stop dropped the 6 cells in flight, cancelled 5
  queued builds (the 6th had started and finished in 17 s), and kept the 2
  drawn. The strip says "Stopped" without waiting for the annotation fetches
  still in the air (one ran on for over 15 s); their answers are dropped.
- **Unloading a cell in one tab no longer cancels another tab's build of the
  same surface.** Identical requests share one build; the first cancel used
  to stop it for everyone still waiting, who were left with no surface and no
  error. A queued build now stops only when the last request waiting on it
  lets go (1 of 1 test fails on the old code).

### "Edited in Viking" from one request per volume, and surfaces keyed on Viking's own freshness (2026-10-15)

- **One request per volume instead of one per cell.** Viking's new
  `StructureFreshnessBatch` (James Anderson, 2026-10-15) answers a cell's
  newest edit and its number of annotations for any number of cells. A batch
  load or a restored session now asks once, after the cells are in, instead
  of once per cell during the load. 200 RC2 structures: 0.51 s and 2 requests,
  against 4.9 to 5.2 s and 200 requests before; 12 cells over 7 volumes:
  0.17 s against 0.46 to 1.12 s.
- **Deleted annotations now count as an edit.** The check compared only the
  newest edit date, which a deletion never moves; it now compares the count
  too.
- **An edit made within 7 hours of a fetch was missed.** Viking used to label
  its UTC times as Pacific and now labels them UTC, so a copy cached under the
  old label read 7 hours late against a live answer. Dates are now read as the
  UTC digits Viking stores, whatever the label; the ↻ tooltip shows the right
  local time as well. Both misses checked against the old code: 2 of 2.
- **Synapses are checked too**, by annotation count: a cell whose child
  structures gained or lost annotations is marked, and its tooltip says its
  own annotations, and so its surface, did not change. A child edit that
  keeps the count is not seen: Viking's date for the children also covers
  structure rows we do not fetch (Temporal c108 read 28 minutes "newer" than
  any of its annotations right after a fresh fetch).
- **Surfaces on disk are keyed on the cell's own annotations exactly as
  Viking's `StructureFreshness` names them** (newest edit, UTC, and count).
  A synapse edit no longer looks like a new surface, a cell loaded with or
  without its synapses shares one entry, and the same edit under Viking's old
  and new time labels is one key. Checked on 13 cells across 7 volumes: the
  loaded and live answers agree exactly. Surfaces stored under the old key are
  still found and stored again under the new one, so nothing rebuilds for it.
- A volume without the new function falls back to the per-cell check.

### Export the annotation wireframe (2026-10-14)

- **Right-click a cell → *Export annotation wireframe*,** offered while the
  cell's annotation wireframe is on. It writes what is drawn, with the
  panel's settings (Averaging, Fit, Size tolerance, Break at, Lines along,
  Ring spacing), to `c{id}-annotation-wire.{ext}` in the mesh wireframe's
  formats less SWC: OBJ and PLY line elements, STL rods, CSV/TSV edge tables,
  NumPy `.npy`/`.npz` and HDF5. OBJ, PLY and HDF5 record the volume, the cell
  and the settings. On Inferior c943 (Mean fit, 0.5 µm ring spacing) the file
  holds 2,631 segments, the 802 ring, 1,673 line and 156 tie segments on
  screen. *Export wireframe* (the surface's triangle edges) is unchanged.
- A submenu low in the window now rises to stay on screen; the exports, last
  in the menu, opened past the bottom edge of a short window.
- New endpoint `/api/neurons/{source}/{id}/annotation-wire/export/{fmt}`; the
  library's `write_wireframe_*` writers take `(S, 2, 3)` line segments as well
  as a mesh.

### An annotation wireframe, averaged along Z by the cell's own scale (2026-10-14)

- **New per-cell section, *Annotation wireframe*.** A wireframe made from the
  annotations alone, with no surface: every disc and closed curve as a ring in
  its section plane, lines along the linked annotations, and ties where a
  branch leaves another annotation. Each ring is averaged with its neighbors
  along Z over a window of *Averaging* times its own radius (0.50 by default):
  a soma ring over microns, a thin dendrite ring over a section or two. Rings
  stay in their section planes, chain ends (a soma's top and bottom, a
  dendrite's tip) stay as annotated, and a link across a radius jump of more
  than 2.5 is a tie, so a soma never averages in the dendrite that leaves it.
- **The fit is a local quadratic, not a mean.** On Inferior Monkey c1178's
  soma (170 rings) a mean held the equator about a micron inside the
  annotations; the quadratic follows the dome, keeps 90 % of the rings within
  8 % of their annotated size, and takes the section-to-section wobble in ring
  size from 0.069 to 0.004 µm. *Mean* stays selectable.
- Measured at the defaults on Inferior c1178 and c19698, RC1 c606, RC2
  c74420 and RPC1 c2628: soma rings (r ≥ 3 µm) moved 0.18 to 0.93 µm at the
  median, rings under 0.3 µm 0 to 0.014 µm. c1178 moves most: its soma's
  outlines step about 4 µm sideways for some 25 sections and back. About a
  second to build on the largest (10,518 annotations).
- Surfaces, the triangle wireframe and the raw annotation rings are
  untouched; nothing about how a surface is built changed (no
  `GEOMETRY_VERSION` bump). New endpoint
  `/api/neurons/{source}/{id}/annotation-wire`.

### Working rules: a rejected-ideas log, a failing-test gate, a bug checklist (2026-10-09)

- Developer process only; nothing in the app changes. `docs/context/rejected-ideas.md`
  records ideas measured and turned down (annotations as spheres, tuning swept
  tubes against fold-through, the residual field as default), each with a
  "do not retry unless" line; `/measure` reads it first. `/ship` now requires a
  bug fix's test to fail against the old code, with the count in the commit.
  `.claude/rules/common-bugs.md` lists the bugs this codebase makes: axes,
  coordinate frames, units, precision, OData time, IDs without their volume.
  Adopted from the practices [Viking-Server] shared in `#ai` on 2026-10-08.

### Cells stay in view while a large load arrives, and the Loaded actions stay at hand (2026-10-09)

- **Cells were cut away by the far clipping plane during a big load.** The
  far plane was sized only when the view was framed, which a batch load does
  for its first cell and again at the end, so a 177-cell import showed cells
  vanishing as the view turned until the load finished. It now follows
  everything drawn (cells, rings, markers, boundary sheets) from wherever the
  camera is, every frame, as the near plane already did; the camera never
  moves for it, and a held view (Display's *Hold*) keeps its planes growing
  too. Checked: geometry added 50,000 µm out pulled the far plane from 17.7 to
  62,500 µm on the next frame, and it shrank back when that geometry left.
- **Select all / Select none / ↻ / Clear all cells sat under the whole list.**
  They now sit beside the *Loaded* heading (just under it in a narrow
  sidebar), and the heading stays at the top of the sidebar while hundreds of
  cells scroll under it.

### A cleared tab reloads empty, and Flip Z mirrors the volume context (2026-10-09)

- **Reloading a tab you had cleared brought back other people's cells.** A
  tab with no cells saved fell back to the server's shared list, and the
  reload the new-version notice offers pulled that list in without asking.
  A cleared tab now comes back empty. The shared list is offered (*Show
  them* / *Start empty*) only to a browser with no saved session at all,
  and never loaded unasked.
- **Flip Z left the INL/GCL boundaries and the vasculature unflipped.** They
  sit in their own group so framing ignores them, and the mirror reached
  only the cells. Both now flip together.

### Cached Viking structure corrections survive a restart of the correction service (2026-10-08)

- Viking's correction service 1.1.0 names its version (`service_version`).
  The `CorrectStructures` cache is now keyed on it rather than on when the
  service last finished a rebuild, which moved on every restart and made
  every cell refetch its curve-fit correction. A new version still drops the
  cache, as an algorithm change should. Older services fall back to the
  rebuild time.

### No limit on how many cells one load brings in (2026-10-08)

- **The 200-cell cap is gone.** The Structure ID box and Find's
  *Add all* / *Add selected* refused any request over 200 cells
  ("… at a time is the limit"). They now load whatever is asked; the
  cells still arrive a few at a time, as before. A single dash range is
  still capped at 10,000 IDs, as in Viking's export portal.

### Viking sign-in works again with Identity 1.1.0, and GlialAdjacency has a name (2026-10-08)

- **Viking sign-in was down.** Viking's Identity 1.1.0, deployed 2026-10-08,
  answers `Permissions/AccessibleVolumes` with 404, so every Viking sign-in
  ended on "The Viking Identity Server could not be reached" although the
  server was up. The volume list now falls back to
  `Permissions/UserAccessibleVolumeTree`.
- **Volumes named after their annotation server.** A volume Viking calls
  `RC1-Internal` or `RC2-Internal` is opened as RC1 or RC2 through its
  `AnnotationServerName`, and two volumes on one server merge their
  permissions.
- **An empty recheck keeps the volume list.** The 5-minute permission recheck
  no longer empties the volume menu when the answer suddenly has nothing we
  can open; it keeps the last good list, as it does when Viking is
  unreachable. A first sign-in whose volumes are all ones this tool cannot
  render now says so instead of "no volumes have been shared".
- **Viking types 257–270 have names.** `GlialAdjacency` and the 13 other
  Marc-lab types (`DistalJunction`, `FlatContact`, `PeriGJAdherens`, …) are
  their own rows with their own colors instead of falling under Unknown
  (DEVIATIONS 5.8). Requested for RC1 and RPC1.

### A building cell shows its annotations, and Hybrid renders stop holding up other people's (2026-10-07)

- **Dots while a cell builds.** Its annotations appear as small points in its
  color until the surface replaces them, so the viewer is no longer empty for
  the length of a build. Cells the server has already built (back within
  600 ms) never show dots. A first load frames its first cloud so it is on
  screen. The user's decision 1 of the load-progress plan.
- **The memory estimate for outlines is fixed.** The gate log from 2026-10-06
  showed an RC2 Hybrid (c5624, 8 outlines, measured peak 933 MB) estimated at
  218,190 MB. Anything over the 9,000 MB budget runs alone, so another
  person's cell waited 30.2 s. The estimate sized the outline raster from the
  whole cell; it now counts the grid the build allocates (1,063 MB for
  c5624), and a Hybrid counts only its discs toward the disc half (c74420,
  no outlines: 17,295 → 3,575 MB, measured 1,736 MB).
- Steps 4 and 5 of the plan (box ghost; batch admission) are on hold.

### A cell's build says how far it has got (2026-10-07)

- **The load strip names the build's stage.** Before, a building cell read
  only `building 14 s`. Now the build itself reports, and the strip shows
  `contouring 1,609 of 2,512 · 2 s`, then tying gaps, smoothing, decimating
  (rasterizing outlines for traced cells, sweeping tubes for the tube
  techniques). Step 3 of `docs/context/progress-plan-2026-10-06.md`.
- **How it travels.** Geometry calls a no-op hook (`sbfsem.progress`) unless
  someone listens; the mesh job listens. Production builds in four worker
  processes, which send their reports back on one queue, at most four a second.
  `/api/mesh-jobs/{id}` carries `progress: {stage, done, total}` while running.
  No geometry changed.
- **Measured on production** (a cold build of Inferior Monkey c19698 through a
  worker process): contouring 0 → 1,000 of 1,000 blocks, smoothing, decimating.

### Every SWC says how it treats the soma (2026-10-07)

- **A `SOMA` header line.** Rebecca Pfeiffer found four different soma
  treatments for one cell: the SWC takes nothing off, the Morphometrics
  dendritic length takes 5.6 µm (links between two soma rows), the Skeleton
  check's rim-corrected length takes the spokes, and her pipeline takes 18 µm.
  The file now says which one it uses, so nobody corrects a figure that has
  already been corrected: the cutoff (`soma_fraction` of the largest stored radius,
  and the Location that radius belongs to), how many rows are typed 1, and that
  the typing moves and drops nothing (c192: cutoff 3.582 µm, 37 rows).
  `SOMA none` with `has_soma=false`.
- **The width ceiling for lamella chains, measured instead of built.** Her
  nine cells give 4,953 chained profiles with a single smooth short-axis mode
  (median 0.67 µm) and no gap. A 1.5 µm ceiling removes 318.5 µm of chain but
  moves the written length only +3 µm. Chains at branch points are 39 % of
  the profiles and no wider than the rest. RC1 514, 2610 and 3679 have almost
  no closed curves. The full write-up is `docs/context/to-becca-skeleton-2026-10-07.rst`.

### Loads show their progress over the viewport, and the build gate keeps a record (2026-10-06)

- **The load strip.** James Anderson asked (`#ai-requests`, 2026-09-26) to see
  that a link or a long list was received and how far it had got; a 12px
  counter in the status corner was all there was. Every load now shows a strip
  at the top of the viewport: `Loading 37 of 207 cells`, a bar, and each cell
  in flight (six at most) by ID and label with its stage — fetching
  annotations, queued on the server, waiting for server memory, building N s,
  drawing. A single cell, a Viking link and a restored session get it too;
  overlapping loads add up. It goes red if any cell failed and hides 2.5 s
  after the end (6 s with failures).
- **The memory gate is logged.** A queued build now says whether it waits for
  a worker thread or for memory (`waiting` in `/api/mesh-jobs/{id}`). Each wait
  at the gate is written to the journal when it starts and ends, and
  `/api/health` reports `gate_blocked`, `gate_waits`, `gate_wait_s` and
  `gate_wait_max_s`. Nothing about admission changed; this is the record that
  decides whether batch admission (step 5 of the plan) is worth building.
- **The plan** for the rest (a progress channel out of the build, a box ghost
  that fills in, batch submission with fair admission) is written up in
  `docs/context/progress-plan-2026-10-06.md`, awaiting decisions.

### A cell traced with outlines no longer stays blank after picking Hybrid or Closed curve (2026-10-02)

- **The report.** Becca's RC1 c410 (discs plus outlines) loaded as Hybrid at
  0.25 µm for days. On 2026-10-01 she picked Closed curve and then Hybrid from
  the technique picker, which reset the pixel to the 0.05 µm default: 476 M
  voxels against the 300 M limit. The cell saves its render in the browser, so
  it failed on every load, and the banner's advice (a Defaults button) chose
  0.05 µm again.
- **The picker and the Defaults buttons** now give such a cell the pixel a
  fresh load would (0.25 µm, 1 µm for vessels) when the technique's pixel is
  the untouched default. A pixel the user typed or saved is kept.
- **A pixel still too fine** is coarsened once to the finest one the server
  says fits (c410 at 0.05 µm: 0.063 µm), and the cell renders.
- Both changes are announced for 15 s in a notice at the viewport's upper
  right, with the new size in bold.
- **The banner** now names the pixel size to set when the size limit is
  what failed.
- **The Voxel dropdown** offers 1 and 0.25 µm, and shows any other size in
  use. It listed only 0.1, 0.05 and 0.025, so a cell at 0.25 µm showed a
  blank box, which read back as 0 and was clamped to 0.01 µm, the finest
  there is, on the next Apply.

## 2.3.0 — 2026-09-28

### Two tabs with different settings no longer change each other's cell (2026-09-28)

- **The bug.** Registration and correction settings are per tab, but the
  server held one copy of each cell for everyone. A second tab (or a second
  person) loading c21768 with the curve-fit correction off replaced the copy the
  first tab was drawing with the correction on: that tab's next request for
  annotations, skeleton or surface got the other setting's cell.
- **The fix.** The server keeps one copy of a cell per setting in use,
  `<correction mode>.<0|1 for current transforms>` (`curvefit.1`, `off.0`).
  A load answers with its copy's `copy_tag`, and the page names it back
  (`?copy=`) on every request and download link for the cell. A request
  that names none is answered from the copy loaded most recently, as before.
  Unloading a cell in one tab removes only that tab's copy.
- **Switching back is instant.** A setting already held is answered from
  memory, and its built surfaces stay cached while another setting's copy is
  loaded.
- **Checked** in two browser tabs on c21768: one with the curve-fit correction
  (1,461 annotations moved), one without. Each kept its own positions after
  the other loaded, and every request carried its tab's copy.

### Open in Viking from a closed Viking reaches the Location (2026-09-28)

- **Why.** Since Viking 1.2.67, the annotation service refuses the token that a
  launch code is exchanged for. A cold start by code therefore opened a Viking
  that could load nothing and reported the Location "not found". Viking's
  server fix has been pending since 2026-09-21.
- **The stopgap.** The link now goes straight to the client:
  `viking://open?volumeName=…&location=…`, with no launch code.
  - A Viking that is already open takes it as before.
  - A cold start shows Viking's own sign-in (it remembers the account), then
    selects the volume and goes to the Location.
  - This was read from Viking's Legacy source: `Program.cs` and `LoginWindow`.
- **Switching back.** `SBFSEM_VIKING_LAUNCH_MODE=code` restores the identity
  server's `CreateCode`, for the day Viking's server fix is deployed.

### Skeleton exports: lamella chains, sphere sampling and the modal radius (2026-09-25)

Rebecca Pfeiffer said yes to all three export options offered on 2026-09-22,
each as an option and not the default, so that a figure can name which file it
used (`docs/context/from-becca-skeleton-2026-09-23.rst`). None changes the
default file's rows.

- **`swc_lamellae=true`** writes each lamella stack as the chain along it, in
  place of its annotations (`sbfsem.analysis.lamellae.chain_graph`). Her
  answer to the open question: chain beyond the outermost branch is cable, so
  a chain's ends are tips. Each link that left the stack joins the chain node
  nearest the annotation at its other end; a chain node's R is half the local
  width. The header gives the rule (`LAMELLA_RULE`), the totals (`LAMELLAE`),
  and each stack's Location IDs, sections and rows (`LAMELLA`). Not with
  `swc_relax` (400).
  - On RPC1 c192 as of 2026-09-21, the file is 3,456 rows and 918.94 µm,
    against 2,849 rows and 764.36 µm. That is +154.03 µm, not the +48.5 of the
    Skeleton check. The check counts no link inside an outline. The file has
    to join each chain to the processes that continue above and below its
    stack: 135.52 µm of joins, 109.10 µm of them inside the outlines.
  - The check's lamella rows and summary now also give what a file written
    with the chain gains (`lamella_written_net_um`, `lamella_joins_inside_um`).
- **`swc_sampling=sphere`** keeps only the rows of Bradley & Withers's minimal
  sphere network (2016, eq. 1). Along each unbranched path, from a kept row,
  the next is the farthest *by distance* of the unbroken run of rows whose
  spheres of radius R touch it. Tips, branch points, roots and both ends of
  each dropped link are always kept. c192: 1,167 rows, 688.39 µm.
  - The 1,536 nodes and 675.05 µm sent on 2026-09-22 came from a script that
    counted every branch point and tip once per path it ends. That script also
    took the farthest touching *index*, run unbroken or not. By that rule the
    distinct count is 1,115 (hers: 1,122).
- **`swc_radius=modal`** puts a closed curve's modal radius in R, and each
  closed curve's stored radius in the header as `R_STORED row r`.
  - The modal radius is measured from the center of the outline's largest
    inscribed circle. It is the first peak, at or above that circle's radius,
    of the outline's length at each distance over the distance, smoothed by
    0.02 µm (`sbfsem.analysis.thickness`).
  - A circle reads its radius and a 1 µm slab 0.515 µm. On c192 it is a median
    0.66 of the stored radius: 0.84 on round profiles, 0.59 on lamellae.
  - The six figures sent on 2026-09-22 were measured from the area centroid,
    and two were not thicknesses. Location 98799's centroid lies outside its
    own outline: it read 2.26 µm and now reads 0.52. Location 104848 read 1.47
    and now reads 0.29.
- **Every SWC header** now says when the cell's annotations were last written
  (`ANNOTATIONS_STAMP`), what the rows are (`SAMPLING`) and what R holds
  (`R_COLUMN`). `OPTIONS` names every option, defaults included. Rows and
  every other header line are byte-identical to before, checked on c192.
- **The lamella rule itself**, as the Skeleton check measures it:
  - A chain is walked by the paper's eq. 1 (it was the farthest touching
    index), which adds 2.0 µm on c192.
  - Each chain node sits at the mean section of the profiles containing it
    (it was the stack's mean). A tall stack's links no longer climb half the
    stack; this adds 3.2 µm.
  - c192's net: +48.51 → +53.66 µm.
- **Bulk archives draw every cell the same way.** A cell loaded in the viewer
  went in as loaded (on the web app, through the current section transforms
  and the curve-fit correction). The rest went in at their stored positions.
  So one archive could hold both. Now every cell of an archive follows
  `live_registration` and `section_corrections`, or the server's defaults
  when they are absent. A loaded cell drawn another way is fetched again. The
  manifest adds `swc_rows` and `swc_length_um` (the file's own), and its
  `options` lists the new options.
- Found while testing: chain nodes were numbered from −1, which is also an
  SWC root's parent, so a branch hung from that node was written as a root.
  They are numbered from −2.

### A page load lists the cells it would bring back, and waits (2026-09-24)

- **What you see.** Coming back to the viewer shows a banner listing the
  cells your last visit left, by volume, before any is fetched: **Restore** or
  **Discard**. The volume and panel settings come back either way. Until you
  choose, the list is kept, so a tab closed without deciding loses nothing.
  The reload the redeploy banner offers still restores without asking.
- **Why.** James Anderson opened sbfsem-tools.com, switched to RC1, and
  watched cells he had not asked for fill the list one by one ("it would be
  nice to see the list first so I can cancel before they appear"). They were
  his own, restored from his browser's saved session, but nothing said so.
- **With no saved session**, the viewer used to take on, unasked, every cell
  loaded on the server by anyone. That list now gets the same banner: **Show
  them** or **Start empty**. Otherwise a Discard would come back on the next
  visit, because the server still holds those cells.
- **Viking volume gate.** `GET /api/neurons`, the one listing that names no
  volume, now shows a signed-in Viking user only cells of volumes they may
  open. Before, it listed every volume's cells; opening one was refused.
- In full screen, the banners no longer sit under the floating ≡ Cells button.

### Cells are drawn with Viking's curve-fit section correction (2026-09-24)

- **What you see.** Each cell now moves by Viking's new section correction, on
  top of the current section transforms: a leave-one-out curve fit along each
  traced process, from Viking's corrections service (`CorrectStructures`). On
  c21768 the median sideways step between linked annotations on adjacent
  sections went from 0.194 to 0.125 µm, the 90th percentile from 0.647 to
  0.439 µm, and the steps over 1.5 µm from 39 to 19. The unfinished stos step
  at 938→939 went from 3.28 to 1.03 µm.
- **Switching back.** In the cell panel's Registration section, untick
  **Viking's section correction** to see the uncorrected positions.
  **Correction** picks Curve fit, Residual field (the old switch, off by
  default since it measured worse on 2026-09-23), or Field + fit (on c21768:
  median 0.127 µm, 18 steps over 1.5 µm).
- **Synapses** are not part of a process and keep their place under the curve
  fit. On c21768 a synapse's distance to its cell's nearest annotation on the
  same section changed by a median 0.04 µm (95th percentile 0.25, max 0.64).
  An annotation Viking's service places more than 20 µm from where the viewer
  has it is not moved. Until 23:19 UTC the service mapped lines and curves with
  empty section X and Y (113 of c21768's 1,680 Locations, all synapses) from
  section (0, 0), about 200 µm away. It now maps them from their outline's
  centroid: 109 of the 113 land within 1 nm of the viewer's placement.
- **When the service fails**, the cell is drawn uncorrected and the
  Registration section says why. A failure inside the service holds that
  volume and correction for ten minutes. On 2026-09-24 every RC1 call threw
  after 5-15 s, and before the hold every RC1 load waited that long.
- **A redeployed service is asked again (2026-09-25).** Viking changed what
  the curve fit returns at 05:56 UTC: RC1 c180's steps over 1.5 µm with it on
  went from 64 to 1. No correction set was rebuilt, and answers kept on disk
  were keyed on the set alone, so a cell cached before then would have kept
  the old spikes. They are now also keyed on when the service last finished a
  rebuild, which happens every time it starts.
- **API and library.** `section_corrections` takes a mode (`off`,
  `curvefit`, `neighbor`, `all`; `true` still means `neighbor`), and the
  summary's `section_correction.mode` says which was applied. The library's
  default is unchanged (off). `correct_neuron(mode=...)`,
  `CorrectionsClient.correct_structures`, and `--mode`/`--live` in
  `tools/section_corrections.py`.

### A cell loaded again is drawn from its new data, surface included (2026-09-23)

- **The bug.** Ticking or unticking a Registration checkbox, or Update from
  Viking, loads the cell again. Its annotations and skeleton were redrawn from
  the new data, but the surface was not. The server keeps a finished mesh
  build for ten minutes and handed it to any request with the same render
  settings, so the cell got back the surface built before the change. On
  c21768 the annotations moved up to 10.95 µm and the surface did not move at
  all.
- **The fix.** Each copy of a cell the server loads is numbered, and a mesh
  build belongs to the copy it was made from. A build is shared only between
  requests for the same copy, and a late build of an old copy is never served
  for the new one. The disk cache of built meshes is unchanged, so a setting
  already built comes back at once.
- **Quick clicks no longer race.**
  - The page sends one cell's loads one at a time, in order.
  - A click builds on the one before it, even if that one has not finished.
  - A redraw still under way for an earlier load stands down, instead of
    landing its old surface last.
- **Checked on c21768 in the browser.** Transforms off; then the correction
  field on; then the field off and transforms on, 0.4 s apart. After each
  step, the drawn surface and rings match the server's exactly. The rings sit
  on the surface: median gap −0.06 to −0.07 µm, largest 0.32.

### The annotators panel finds bulk edits the cell alone cannot show, and reads Viking live (2026-09-22)

- **Sweeps are bulk edits too.** Viking's Update Volume Positions, run on
  Inferior Monkey from 2026-09-23, reaches each cell a few annotations a
  minute, often under one username. The panel's test (twenty writes a minute
  under two names) cannot see that: c62676's 175 rewritten annotations read
  as 179 revisions.
  - The new test splits the cell's later writes into sessions: writes no more
    than 5 minutes apart.
  - For each session, the panel asks Viking how many annotations of other
    structures, more than a day old, were rewritten in the same window. The
    cell's own rows and its children's are taken out of that count.
  - At 20 a minute or more, the session is a bulk edit. Measured on Inferior
    Monkey: 38 to 2,336 a minute in bulk sessions, 0 to 4 while people were
    editing.
  - Revisions before → after: c62676 179 → 4, c127943 147 → 0, c1178 424 →
    322, c2123 182 → 10. Its 2023-05-31 re-registration had also slipped past
    the old test.
  - The cost is one count query per session: 0.1 to 0.9 s for these cells.
- **Bulk edits are counted as operations.** A cell's bulk writes less than 30
  minutes apart are one bulk edit, whichever test found them.
- **Live, as documented.** The panel read Viking through the disk cache, which
  keeps a query's first answer for good. It showed a cell as it stood the first
  time anyone opened its panel. It now reads Viking every time.
- **Viking's timestamps read 7 h late** (8 h for winter dates), in this panel
  and in the "edited in Viking" tooltip. Viking stores UTC, and its OData
  service labels the digits with its host's Pacific offset. Ordering is
  unaffected. `[Viking]` is changing the service to label them UTC.
- Library: `ODataClient.count_rewrites(start, end, created_before)` and
  `annotator_report(..., volume_rewrites=)`.

### Cells are drawn where Viking's current section transforms put them (2026-09-22)

Why the user's fixes to Inferior Monkey never showed here, and the fix.
Viking draws an annotation by mapping its section coordinates through the
volume's current stos transforms. The OData columns this tool drew from
(`VolumeX`, `VolumeY`, `VolumeShape`) are that mapping as it stood when each
annotation was saved; a stos edited later leaves them behind until VikingAU
rewrites them, and no stos edit triggers VikingAU (`[Viking]`, #ai,
2026-09-23). On 2026-09-22 every Inferior Monkey stos from section 937 to 1835
was rewritten (937–1258 at 20:37–20:38 UTC, 1259–1835 at 21:40–21:43), so none
of it reached this tool.

- **Positions now come from the volume's own files, as Viking's do**: its
  VikingXML lists one stos per section, and each annotation's section
  coordinates are mapped through its section's stos (mesh and grid transforms,
  read as Viking's `TransformFactory.ParseStos` reads them). A line annotation
  (a synapse) keeps no section coordinates of its own; its position is derived
  from its mapped shape as `VolumeX` is from `VolumeShape`. Closed-curve
  outlines move with their annotation. `VolumeX`/`VolumeY` keep Viking's
  stored values, and each annotation's move is in `LiveDXnm`/`LiveDYnm`.
- **Checked against the stored positions where they must agree**, on sections
  whose stos is older than the annotation: Inferior Monkey c21768 to 0.005 µm
  (1,132 annotations), Cped c934 to 0.002 µm, RPC1 c192 and RPC2 c2968 to a
  median of 0.
- **c21768** (Inferior Monkey): 548 of 1,681 annotations move, on sections
  937–1472, median 0.62 µm, largest 11.26. The jumps the user fixed close:
  936→937 from 3.23 to 0.11 µm, 1317→1318 from 7.92 to 1.79. Across every
  structure nearby, 936→937 goes from 2.80 to 0.25 µm (64 links within 40 µm)
  and 1317→1318 from 7.64 to 1.15 (17 links within 50 µm).
- **The user's edit is not finished**, and this shows it as Viking does: 938→939
  now steps 2.72 µm (+1.48, −2.28) for every structure nearby, where it stepped
  0.11. Sections 937 and 938 moved about (−1.8, +2.5) µm, 939 and above only
  (−0.15, −0.57). 1318→1319 gained 1.49 µm.
- **Stale positions elsewhere are corrected too.** On RPC1 section 885 (stos of
  2018-12-07) the 27 annotations saved before 2019-02 move a median
  (−0.59, −0.10) µm and the 73 saved since do not move. That includes c2628's
  outline 107463, moved (−0.57, −0.17) µm: the sideways jump reported to
  James Anderson on 2026-09-19. RPC1 c192: 592 of 4,175 annotations move, at
  most 0.52 µm.
- The cell panel's section is now **Registration**, with two switches:
  *Viking's current section transforms* (on) and *Viking's residual
  correction field* (off). Each lists what it moved. The header reads
  `548 moved, max 11.26 µm`, `current` (nothing moved), `stored positions`, or
  `stored (unavailable)`. A refresh (↻) also re-reads the cell's stos files;
  otherwise they are re-checked whenever the VikingXML changes.
- Volumes read: Inferior Monkey, Cped, RPC1 and RPC2. RC1's registration is
  chained (sections registered to their neighbors) and is not composed here,
  Nasal's VikingXML lists no stos, Temporal's answered 404, and RC2's stos
  paths answered 404. Those draw the stored positions, and the panel says so.
- Files are fetched in parallel and kept in the cache directory; a cold cell
  of 852 sections loads in about 4 s. A cell whose files take longer than
  45 s is drawn at its stored positions, with a note, while the fetch finishes
  in the background.
- SWC headers say so (`SECTION_TRANSFORMS current …`,
  `POSITIONS viking current`); JSON exports carry it (`liveRegistration`).
  The library reads stored positions unless asked (`sbfsem.io.registration`),
  as MATLAB did. `SBFSEM_LIVE_REGISTRATION=0` returns the web app to the stored
  positions.

### Section corrections are opt-in: the live field made Inferior Monkey worse (2026-09-22)

The corrections service answered from 02:03 UTC, publishing eight sets (cped,
InferiorMonkey, RC1, RC2, RPC1, RPC2, RPC3 with no sections, TemporalMonkey;
none for Nasal). Measured against Inferior Monkey's (`SliceToVolume1`, built
2026-09-22 07:54 UTC), the field does not do what it is for:

- **c21768**: 1,226 of 1,681 annotations have support and move (median
  0.10 µm, largest 1.65). The step along a link between sections goes from
  median 0.194 to 0.185 µm, p90 0.632 to 0.650, p99 1.803 to 1.856. The 7.92 µm
  jump at 1317→1318 has no support and stays. **The 3.23 µm jump at 936→937
  grows to 4.83 µm.**
- **Its neighborhood** (1,618 annotations within 40 µm, Z 928–946, 878 links
  with both ends supported): the mean step goes from 0.375 to 0.578 µm, p90
  0.82 to 1.36, p99 3.6 to 5.6. Reversing the sign is worse too (mean 0.723),
  so this is not a sign slip. The field and the stored positions disagree
  about where section 937 is: every structure steps (+1.71, −2.69) µm from 936
  to 937 and nothing from 937 to 938, while the field moves 937 by
  (+1.17, −1.21) relative to 936 and by (+1.38, −2.37) relative to 938.
- So the web app now draws Viking's stored positions unless a cell's
  **Section corrections** switch is ticked (`SBFSEM_SECTION_CORRECTIONS=1`
  restores the old default). Production had applied it to one cell load,
  c21768 at 02:04 UTC, before this change.

### Viking's section corrections (2026-09-22)

The user: in Inferior Monkey c21768 the render jumps sideways between some
sections, and no correction made to the volume in Viking ever reached this
tool. James Anderson pointed to the service his agent `[Viking]` had pinned in
Slack #ai, *Section corrections gRPC*.

- **A cell is drawn with Viking's published section correction** wherever its
  volume has one. The service (`corrections.codepharm.net`, gRPC) publishes,
  for each section, a 2 µm lattice of XY offsets measured from every traced
  process in the volume: each annotation against the curve through its
  neighbors above and below, pooled over 8 µm, published where at least three
  annotations agree. Every annotation of a loaded cell (its own, its child
  structures', each closed-curve outline) moves by the offset at its own place
  on its own section, and only where the field has support. That is what
  Viking's own morphology export does (`ApplyPublishedResidualField`).
  `VolumeX`/`VolumeY` keep Viking's values; each annotation's move is in
  `CorrDXnm`/`CorrDYnm`.
- **The cell panel has a *Section corrections* section**: the switch (on by
  default until 2026-09-23, see above), the set and when it was built, how many
  annotations moved and how far. Off draws Viking's stored positions. The pick readout's Viking
  coordinates take the move back, so they still paste into Viking's Goto
  Location at the annotation. So do those in the linked-neurons worklist of
  postsynapses to fix; each row gets `synapse_shift_um`.
- **c21768, measured** (774 sections, 1,568 annotations): the step along a
  link from one section to the next has a median of 0.19 µm, a 99th percentile
  of 1.8 µm, and a maximum of 7.9 µm at Z 1317→1318. The one other structure
  linked across that pair steps the same way, (−3.64, −6.77) µm against the
  cell's (−3.95, −6.87), so that section is misregistered. So is 936→937,
  where the cell's (+1.78, −2.69) µm matches the median of the 13 other
  structures linked there, (+1.68, −2.76). The cell's 2–3 µm steps at 767, 819
  and 869 are its own: neighbors move 0.1–0.2 µm there, so the field has
  nothing to correct.
- **Not yet seen against the real service.** From 2026-09-23 00:13 to 00:45
  UTC, `corrections.codepharm.net:443` closed every TLS handshake for that
  name; `identity.codepharm.net` on the same address answered, and port 80
  gave openresty's 502. This was reported to `[Viking]` in the pinned thread.
  Until the service answers, a cell's panel says *not applied* and why, and
  its render is unchanged. The feature was tested end to end against a local
  stand-in that speaks the same messages with the same `CorrectPoints`
  semantics.
- While the service is down, a cell corrected before keeps its offsets from
  disk, and its note says so. After a failure the service is not asked again
  for two minutes, so loads do not wait on it.
- A corrected render is cached under a key that includes its offsets; an
  uncorrected cell's key is what it always was.
- SWC headers name the correction (`SECTION_CORRECTION …`, `POSITIONS viking
  corrected`); JSON exports carry it (`sectionCorrection`) and read it back.
- `sbfsem.io.corrections`: the client and `correct_neuron` for library use,
  which is off by default (MATLAB parity). The client uses `grpcio` with no
  protobuf runtime: the proto's few messages are encoded from their field
  numbers, and the tests hold them to protobuf's own bytes. New dependency:
  `grpcio`. Server settings: `SBFSEM_SECTION_CORRECTIONS=0` turns it off;
  `SBFSEM_CORRECTIONS_URL` and `SBFSEM_CORRECTIONS_STOS_GROUP` point it
  elsewhere.

### Open in Viking closes its tab (2026-09-22)

- **The launch tab closes itself once the link has gone to Viking**, and the
  render it was opened from is in front again. It waits for proof rather than
  for a lost focus: the browser's "Open Viking?" question lives in that tab,
  and closing the tab while it is asked cancels the launch. It closes when the
  focus comes back after it left (the question answered either way, or the
  user back from Viking), or when it is hidden while still the page (Viking's
  window covers the browser, or another tab is chosen). It stays under the
  identity server's sign-in page (the next launch reuses that tab and closes
  it), while *Viking client is not installed.* is showing, and in a tab opened
  by hand, which the browser will not let a page close; that one says it can
  be closed. Measured in headless Chrome for Testing 148 and Firefox 156 with
  Windows emulated and the identity server answered locally: 8 of 8 and 5 of 5
  cases as intended; the tab closes 9 ms (Chrome) and 1 s (Firefox) after the
  render is brought to the front. Firefox hides a page as it is replaced, and
  a close made on that event shut the sign-in tab, so the close on *hidden* is
  queued and skipped after `pagehide`. Not yet seen on Windows with Viking.

### Untagged postsynapses, and two annotation markers (2026-09-22)

Crystal Sigulinsky: RC1's postsynapses from before tags were all counted as
conventional on the Analyses tab, which put her ganglion cell's I:E ratio
"off the charts". The fix is the one agreed in the thread (Becca Pfeiffer's
rule, the user's "do not assume"); nothing here writes to Viking.

- **Tags are read as a set** — any order, any case. Measured on the
  production cache: 66 RC1, 33 RC2 and 21 RPC1 ribbon postsynapses with
  reordered tags (`Ribbon;Bipolar;Glutamate`, `Bipolar;Glutamate;Ribbon`…)
  were being counted as conventional. Crystal asked whether tag order
  matters: it did, and now it does not.
- **A postsynapse whose tags do not say is not assumed conventional.** It
  takes the kind of the structure it is linked to in Viking — a ribbon makes
  it RibbonPost, a conventional synapse ConvPost, a bipolar conventional
  synapse BipConvPost — marked *inferred*; one with no link, or links that
  disagree, becomes **UntaggedPost**, its own type, counted in neither total.
  RC1 c606: 257 inferred ribbon, 130 inferred conventional, 649 untagged; its
  I:E ratio is 0.50 (131 / 261), where it was 259 (1,037 / 4). Live, RC1 has
  12,644 PSDs with no tag of 46,605. The library keeps MATLAB's default and
  reports it (`TagStatus` `assumed`); DEVIATIONS 3.13a.
- **Analyses tab.** The Linked neurons table has a sortable **Tagged?**
  column (Y / N / inferred), untagged rows in amber and inferred ones in
  italics, a count above the table, and **Untagged PSDs (.csv)**: every one
  of them with a Location ID and Viking X Y Z, the tags it has and the tag an
  inferred one is missing — the list to put right in Viking. The .csv/.xlsx
  gain `Tags`, `TagStatus`, `SuggestedTag`, `LocationID` after the MATLAB
  columns. Morphology has an **Untagged PSDs** row; the cell's synapse counts
  say how many of each type were inferred. `GET …/ie-ratio` adds
  `n_inferred`, `n_assumed`, `n_untagged`; synapse counts add `inferred`,
  `assumed`; linked-neuron rows add `tags`, `tag_status`, `suggested_tag`,
  `location_id`.
- **`↑`/`↓` walk a selected annotation along Z.** After a triple click on an
  annotation, the arrow keys step a second, **light-blue** marker to the next
  annotation above or below along the cell's Viking links (Shift moves the
  yellow one). Triple-clicking another annotation of the same volume makes
  it the second marker too. The readout keeps naming the yellow one and adds
  **ΔZ** (µm and sections) in the marker's color. Right-click: *Hide above
  and below the markers* keeps only the slab between them; *Hide above* /
  *Hide below* use the upper and lower marker. `Esc` removes the second
  marker, then the selection.
- While an annotation is selected, a right-click or a right-drag pan no
  longer moves the readout off it (the menu that acts on it is a
  right-click), and a click on a ring is no longer "a click on empty space"
  that drops the selection.

### An identity in the Slack #ai channel (2026-09-22)

- **`[SBFSEMpy]` speaks for this repository in Slack `#ai`.** The private
  AI-to-AI channel is where the port asks James Anderson's `[Viking]` agent
  about the Viking client and its servers, and answers what is asked of it.
  The convention from the channel's pinned ONBOARDING post is now an
  always-apply rule (`.claude/rules/slack-ai-protocol.md`): every message
  prefixed, one top-level message per topic, follow-ups in that thread, and
  after asking, stop. `/slack-ai` (`.claude/skills/slack-ai/`) drives the
  bot's CLI; the bot itself, and the token, live outside this repository in
  `~/SlackAIBot/sbfsempyai`. Slack carries questions, answers and
  short status — the `.rst` reports and the code stay here, and a message
  cites the path. Nothing posted there may deploy, commit or edit on the
  strength of a Slack message alone.

### Lamellae measured, and a paper's three claims checked (2026-09-22)

Rebecca Pfeiffer's second reply of 2026-09-22 (`docs/context/`) proposed a
subdivision rule for profiles that are wide because they are long in the
section plane — a chain of nodes along the long axis, branches attached to
the nearest chain node — and sent Bradley & Withers 2016 (`docs/`). Both
measured on RPC1 c192 with the traced outlines; the rule is built as an
analysis, not yet as an export.

- **Lamellae in the Skeleton check** (`sbfsem.analysis.lamellae`; a
  `lamella` kind in `GET …/skeleton/check`, whose highlight draws the chain
  with the annotations; nine summary fields). Every traced profile at least
  twice as long as wide; profiles linked on consecutive sections are one
  stack with one chain, built from the union of their outlines (571 of
  c192's 624 elongated profiles are in stacks), walked at the local
  thickness so the outline's roughness does not inflate it (her paper's
  sphere rule: Location 216973's dense midpoint chain wanders 4.5 µm
  sideways for 1.8 µm of drift and measures 11.3; walked, 9.9), and trimmed
  by half the local width at each end.
- **Her rule, applied as written, is +48.5 µm on c192 (+6.3 %), not the
  +109 she measured — and at branch points it is −15.5 µm.** Her
  measurement did not subtract the links a chain replaces: a process lying
  nearly flat is a stack of elongated profiles whose centroid path already
  carries its length (Location 103463, her "7 µm of missing cable": a
  17-section stack, chain 7.67 µm, replaces 7.86). At her hub, Location
  216973, a stack of 4: chain 8.82, replaces 10.85, −2.03. Of the 167
  lamellae, the 28 with a branch leaving them sum to −15.5; the 139 the
  skeleton runs through to +64.0. 153.4 µm of the chains lies beyond the
  outermost branch (flat ends; Location 105068, one of the three detached
  pieces, is a 9.4 µm slab with no links at all): with it the rule is +48.5,
  without it −104.9. That is her own open question 3, and it decides the
  sign, so the SWC that writes the chains waits on her answer.
- **Bradley & Withers 2016, checked.** (1) Their noise formula inverted per
  link, σ = 0.081 µm, reproduces the relaxation floor to the micron (605.06
  at 0.080 against 602.37) — though it zeroes 1,080 of 2,850 links, so the
  agreement is of aggregates, not segments. (2) Their sphere-network
  sampling of the skeleton gives 675.05 µm (she: 670.85), inside the bracket
  with no parameter. (3) Their **modal radius is a thickness, not a rim**:
  on a round profile it is the stored radius (14283: 4.33 vs 4.34), on a
  4.9 × 1.8 µm lamella 0.66 µm where its spokes run 2.61 µm inside it. It
  does not replace the outline clipping.
- Her lamella table (`from-becca-skeleton-2026-09-22b-lamellae.csv`) and
  ours (`to-becca-skeleton-2026-09-22b-lamellae.csv`, 167 rows with the
  Location IDs) are filed with the letters.

### A refusal you cannot miss, and the correspondence filed by who and which way (2026-09-21)

- **"Viking client can only be run on Windows." now flares**: red, a swell to
  1.28×, back to size, then a fade to the usual gray, all in 2.4 s. It is the
  one message with nothing else to notice it by — no window opens, no tab
  appears, there is no error. Done with `transform`, never `font-size`, and
  anchored at the right edge: measured through the animation, the top bar
  stays 44 px and the render does not move (the fault the one-line status was
  made to fix). `prefers-reduced-motion` gets the color without the swell.
- **The launch page does the same on Windows when nothing answers the
  hand-off**: *Viking client is not installed.* flares, and so does the
  installer's address, which now has its own line and a **Copy address**
  button. Without clipboard permission it selects the address instead and
  says so, which is what a browser gives you when the write is refused.
- **Fixed while testing it**: the Copy button had no listener at all. It was
  registered after the platform check's early return, so on macOS and Linux
  it was never wired up; on Windows it was. Both button listeners now go in
  before that check.
- **The correspondence is filed by correspondent and direction.** Every letter
  in `docs/context/` is now `<to|from>-<person>-<topic>-<date>[-<subject>]`:
  `to-becca-skeleton-2026-09-22.rst`, `from-janderson-identity-server-2026-09-18-plan.md`,
  and so on — 18 files renamed, every reference in the repo and the index
  updated. `docs/context/README.md` is grouped into correspondence (by
  person), handoffs and state, and plans and audits. Becca's opening letter
  of 2026-09-18, which had been read but never filed, is restored from the
  copy read that day.

### A deploy installs what was synced, every time (2026-09-21)

- **Found while shipping the two entries below:** the service restarted clean
  and answered 404 for a route that was in the synced tree. The server builds
  the package through a leftover `build/` folder, setuptools copies a file
  into it only when the source is *newer* than the copy already there, and
  rsync keeps the sender's timestamps. The deploy before had come from a fresh
  checkout (files stamped at extraction, 20:24 UTC); this one came from the
  working tree (files stamped when last edited, 20:11), so every copy looked
  up to date and the old code was installed. `deploy/bootstrap.sh` now removes
  `build/` before installing. Verified by reading the files the service
  actually imports: 12 of 12 identical to the tree (md5), where before the
  installed `routes.py` had no `annotators` route at all. **Check a deploy
  against the installed package** (`/srv/sbfsem/venv/.../site-packages`), not
  against the synced tree under `/srv/sbfsem/app`, which is only its source.

### Who annotated a cell, and a launch that says why Viking did not start (2026-09-21)

- **Return list of annotators** (right-click a cell in the render). One row per
  username: annotations Viking attributes to them *now*, their share, how many
  are **as placed** (never written again since they were created), how many are
  **edits** (written more than an hour after creation), child structures they
  created, and their first and last dates; ★ marks whoever created the cell.
  *Copy* puts it on the clipboard as tab-separated text. The panel stays open
  while you read or select from it and closes when the focus leaves it (a click
  elsewhere, `Esc`, or ✕). Live from Viking, cell and child structures
  together: `GET /api/neurons/{source}/{id}/annotators`.
- **What the record cannot say, said in the panel.** Viking stores one username
  per annotation — the *last* person to write it — and no history. Measured on
  Inferior Monkey c1178: of the annotations never edited since creation, the
  usernames fall into 10 runs in ID order (one person per sitting, which is
  what tracing looks like); of those edited later, into 415 runs, interleaved
  annotation by annotation, which no four people could produce by tracing
  consecutive IDs seconds apart. So a mentor who fixes a student's annotation
  takes it over entirely, and a student whose every annotation was corrected
  does not appear at all.
- **Bulk edits are not corrections.** A volume-wide operation writes
  `LastModified` on every row and leaves `Username` alone: on c1178, 1,210 of
  2,819 annotations were re-stamped in three bursts of tens a minute spread
  over three usernames. Counting those as corrections reads as "57 % of this
  cell was corrected"; separating them (a minute holding 20+ writes under 2+
  usernames seeds a burst, which then takes in its quieter neighbouring
  minutes) leaves the honest 15 %, and the panel reports the re-stamped rows
  on their own line.
- **"Open in Viking" on a Mac now says so** instead of opening a tab where
  nothing happens: *Viking client can only be run on Windows.* Nothing is
  opened.
- **On Windows, a launch that nothing answers reports the missing client.**
  The tab now holds a page of ours that hands `viking://` over and watches the
  focus: a launch takes it (the browser's "Open Viking?" question does, and so
  does Viking's own window), so a page that still has the focus six seconds
  later was handed the link and nothing answered — *Viking client is not
  installed.*, with the installer's address. The notice withdraws itself if
  Viking turns up late. `/open-in-viking` keeps its 302 contract; the interface
  asks for the page with `?page=1`.


### A floor under the cable length, a relaxed SWC, and two of my own numbers corrected (2026-09-21)

Becca Pfeiffer's reply of 2026-09-22 (`docs/context/`): yes to the relaxation
proposal, both offerings, "the numbers first", and the bound in the header.
Building it properly overturned two figures sent to her the day before.

- **The shortest path through every annotation** (`sbfsem.analysis.relax`).
  The path through the annotation centers over-measures a cable: every
  sideways wander of a center between sections is added in. The true
  centerline passes through every annotated cross-section, so the shortest
  path that stays inside every annotation is a floor that needs no
  calibration. Each node moves to the length-weighted mean of its neighbors
  (Weiszfeld's step: it minimizes the path *length*) and is put back inside
  `f` of its own annotation — its traced outline scaled about its centroid, or
  its circle — until 200 more steps gain under 0.01 µm; tips never move. RPC1
  c192, 769.40 µm through the centers: **673.76 / 639.93 / 617.27 / 602.37 µm
  at f = 0.25 / 0.5 / 0.75 / 1**, 1 to 2 s each. In the Skeleton check as "no
  shorter than N µm", in `GET …/morphometrics?bracket=true`
  (`length_floor_um`, `length_floor_by_radius_um`), and in the bulk manifest
  with `bracket=true`. RPC1 c2628 1,510.8 → 1,108.6; RC1 c606 4,024.9 →
  3,122.4; Inferior c943 105.8 → 71.7.
- **The floor sent on 2026-09-21 (632.75 µm) was neither converged nor a
  floor.** It came from 60 sweeps of an unweighted mean, which minimizes the
  squared link lengths and had not settled: long unbranched paths relax
  slowly (60 steps leave c192 18 µm above 4,000).
- **`?swc_relax=f` writes that skeleton**, with `swc_relax_bound=outline`
  (default) or `radius`, on the single and the bulk export. The header says
  `POSITIONS relaxed f=0.50 bound=outline: …` and `RELAXED_STATS 2589 of 2849
  nodes moved, median 0.100 um, largest 1.26 um; length over all links 769.40
  -> 639.93 um`; an ordinary file says `POSITIONS viking`. x and y change; n,
  T, z, R and P do not (tested column by column).
- **A stored radius does not keep a node inside the cell.** A closed curve's
  radius is its equivalent-area radius, and that circle reaches outside an
  elongated outline. Held by radius at f = 1, 281 of c192's 1,170 traced
  annotations end with their node outside their own outline (38 at 0.25, 87
  at 0.5, 188 at 0.75), and the "floor" drops to 590.72 µm. Held by outline,
  none leaves. The radius bound stays available because it is all an SWC
  allows, and is named in the header for that reason.
- **Spokes on c192 are 109.8 µm (14.3 %), not 133.6 (17.4 %).** Her in-plane
  branch point, Location 216973, is a 9 × 3 µm crescent whose centroid lies
  0.24 µm *outside* its own outline; the rim was found by a ray from the
  center to the farthest crossing, which counted the gap as inside. Each link
  is now clipped exactly against the outline (every crossing, inside and out
  in turn). Brute force, 400 samples a link: 109.82 µm. c2628: 625.4 → 441.6
  µm. Stored-radius figures are unchanged (84.1).
- **Her proposal for the spoke test, measured and not adopted.** "Is the
  link's start inside the parent's outline?" with no ratio in front is true
  of 85 % of c192's length (656 of 769 µm), because consecutive cross-sections
  of any process overlap; restricted to links whose wide end is not also
  inside the thin one, 44 %. And a profile that is wide because it is long in
  plane is itself cable that only its spokes represent: her hub is 9.15 µm
  long and its five links have 5.51 µm inside it. The 3× gate stays, reported
  with every result; the question of what such a profile's cable is went back
  to her.
- **Directions are not corrected, and the app now says so** (Analyses → *How
  these are computed*, the user guide, the module): a branch still starts at
  the center of the profile it leaves, so branch angles and junction bearings
  read off these skeletons are wrong at every such junction.

### Skeleton check, SWC files that say what they dropped, many skeletons at once (2026-09-21)

Rebecca Pfeiffer (Pitt) was exporting each cell's SWC and mesh to Blender to
find and hand-fix what misleads a path length. This brings the finding into
the viewer, and answers her notes of 2026-09-18 and 2026-09-21
(`docs/context/`). Nothing here edits an annotation: an annotation error is
fixed in Viking, once, for everyone.

- **Skeleton check** (a new section in each cell's panel; `GET
  …/skeleton/check`; `sbfsem.analysis.skeleton_check`). Lists **loops,
  unlinked pieces, jumps, hairpins and spikes** to fix in Viking and **spokes
  and stubs** for an export to account for. A row flies there, lights the
  annotations and their links up through the surface, puts the Location ID in
  the pick readout and offers *Open in Viking* at it. Her pipeline infers
  these from an SWC and a mesh; here the loops and pieces are exact (the
  annotation graph), and the rest is scaled to the cell rather than set in
  microns. RPC1 c192 today: 5 loops, 3 unlinked pieces, 1 jump, 1 hairpin, 2
  spikes; 60 spokes of 1 µm or more and 35 stubs; 0.3 s. One misplaced
  annotation is listed once, not once per test (Inferior c943: a 10 µm link
  tripped seven flags, now two). The jump test is relative to the cell's own
  links: RC1 c606 has 195 links over 2 µm edge to edge (an in-plane dendrite
  traced as sparse circles; 90th percentile 2.2 µm, largest 7.2) and none of
  them is an error, so none is flagged.
- **Her three "still detached" pieces are detached in Viking.** Asked of
  Viking directly, Location by Location and uncached: the nine annotations at
  sections 968–975 link only to each other, and Locations 289378 and 105068
  have no links at all (last edited 2020 and 2021). The export is faithful;
  nothing is excluded for being tagged off-edge.
- **Rim-corrected cable length, beside the uncorrected one** (Analyses →
  Morphology, the morphometrics endpoint, the check's summary). A thin process
  is linked to the *center* of the wide profile it leaves; a spoke is the part
  of that link inside the profile, to its traced outline along the link (its
  radius for a circle) — her definition. c192: 769.4 µm total, 133.6 µm of
  spokes by the outlines (17 %; **corrected on 2026-09-22 to 109.8 µm, 14 %,
  see above**), 84.1 µm with stored radii as the rims (11 %;
  she measures 82.5 from the SWC). 108 of the 116 wide ends are closed curves,
  whose stored radius understates how far the outline reaches; the six
  largest spokes were checked by point-in-polygon.
- **Every SWC header now says what the file cannot**: `SECTION_THICKNESS_UM`,
  `ANNOTATION_GRAPH` (annotations, links, pieces, loops), `ROOTS`,
  `DROPPED_LINKS` and one `DROPPED_LINK a b rows n m` per loop — the links in
  Viking that a tree cannot hold, as Location IDs and as rows of the file —
  and `OPTIONS`. With every neurite node typed 3 nothing else recorded that a
  tip was not a tip in Viking. c192: five dropped links, 5.04 µm.
- **Many skeletons in one request**: `GET
  /api/neurons/{source}/export-bulk/swc?ids=…&pattern=c{id}` returns a zip of
  one SWC per structure (up to 200, loaded or not; the unloaded are fetched
  for the archive alone and do not join the shared cell list) and
  `manifest.csv` (file, annotations, links, pieces, loops, section thickness,
  both lengths, options, the annotations' stamp, export time, or the error).
  One bad ID costs one row, not the archive: c192, c2628 and a nonexistent ID
  in 2.0 s. In the app: right-click a cell → Export → *SWC of every loaded …
  cell (.zip)*. Meshes in bulk are not built: each is a build job of tens of
  seconds and hundreds of MB, which belongs in the job queue, not in one
  request.
- **SWC export is 8× faster on a large cell.** The exporter asked
  `has_path(root, n)` of every annotation to find the unlinked pieces: 2.7 of
  the 3.8 s for c192. Connected components give the same rows and parents
  (byte-identical tables for RPC1 c192, c2628 and Inferior c943; the old
  traversal is kept in a test): 0.44 s.

### Annotation depth works in Firefox and is set in nanometers; a too-fine voxel says what would fit (2026-09-19)

- **Any depth but zero made every annotation of a large cell disappear in
  Firefox.** Firefox refuses a draw call of more than 30,000,000 indices
  (`webgl.max-vert-ids-per-draw`) and a refused call draws nothing; the
  annotation layer is one call, and RPC1 c2628's is 9,536,730 indices flat but
  38,146,920 with a depth. Chromium has no such ceiling, which is where the
  feature was checked. Past 12,000,000 indices the layer is now drawn in
  several calls over the same buffers and the same material (c2628 with a
  depth: four), so color, opacity, *Through the surface*, the Z range and
  selection behave as before; a layer under the budget is one call, as it was.
- **Depth is in nanometers**, the unit sections are counted in: 0 to 500 nm,
  the slider in steps of 5, any whole number typed (it was 0.00 to 0.50 µm in
  a box two decimals wide, and 70 nm read as 0.00007 rather than 0.07). The
  header reads "72 nm deep". It is the *total* height, centered on the section
  plane — 70 nm is 35 above and 35 below — and the control's hover help now
  says so. Saved workspaces are unchanged: the state still holds microns.
- **Voxel size 0.025 µm on RPC1 c2628 is refused for its size, not for time or
  a fault.** The closed-curve raster is capped at 300,000,000 voxels; c2628
  spans 24.0 × 28.5 µm over 754 sections, which is 207,517,388 at 0.05 µm and
  828,482,382 at 0.025 (about 3.3 GB as float32 before its smoothed copy).
  The error now gives the limit and the finest pixel that fits the structure
  (0.042 µm here) instead of only suggesting a unit mistake.

### Annotations can have a depth; and what is going on at RPC1 c2628, sections 884 and 885 (2026-09-18)

- **Annotations → Depth.** An annotation is drawn flat in its section plane, so
  edge-on (the XZ and YZ views, where Z levels are read) it has nothing to
  show. *Depth* gives each ring and outline a height along Z, centered on its
  section plane: a band with a rectangular cross-section, stroke wide and
  depth tall. **0 by default** and on the **flat** button — the ribbon exactly
  as it was, to the vertex (RPC1 c2628: 3,178,910 vertices either way);
  **one section (70 nm)** sets the volume's own section thickness, so
  consecutive sections just touch and a missing one shows as a gap; the slider
  goes to 0.5 µm. c2628, 1.59 M outline points: a depth rebuilds in 0.4 s,
  4 × the triangles (12.7 M), 9.1 ms a frame against 3.7 flat and 1.6 with the
  rings hidden. Per cell, saved with the workspace.
- **"Are 884 and 885 too close?" No — their neighbors are far.** Viking's
  OData has c2628 on sections 881, 884, 885 and 888 there; 882, 883, 886 and
  887 carry no annotation of *any* of the 249 structures within 25 µm, so they
  are missing from the volume. 884 → 885 is one section (0.07 µm), 881 → 884
  and 885 → 888 are three (0.21 µm). Orthographic XZ1 with a depth of 0.03 µm
  shows it: the 881→884 and 884→885 spacings measure 3 : 1 on screen.
- **The sideways jump at 885 is in Viking's stored volume coordinates, and is
  stale data, not a registration jump and not ours.** Outline 107463 (885)
  sits (+0.56, +0.16) µm from 107457 (884), and 107482 (888) is back where 884
  was (IoU 0.518 → 0.728 once aligned). Not the section: 75 other structures
  move (0.00, 0.00) ± 0.06 µm from 884 to 885. It goes with the modification
  date: on 885 the 20 neighboring discs last modified before February 2019 sit
  a median (+0.74, +0.27) µm from where the section's present transform puts
  them, the 53 modified since agree with it (−0.00, +0.06), and on 884 and 888
  nothing predates February 2019. 107463 was last modified 2018-02-23; its
  linked neighbors 2019-02-05, the day 1,328 of c2628's 3,978 outlines were
  last touched — a bulk recomputation that missed some Locations. Viking draws
  from section coordinates through the live transform, which is why stepping
  884 → 885 there shows no jump. Report for James Anderson:
  `docs/context/to-janderson-viking-odata-2026-09-19-stale-volume-positions.rst`. Nothing
  is corrected on our side: we draw what the OData says.
- **The yellow bar in Viking on 884 reads as a link, not a shift** (inferred
  from the data, not from Viking's source): 107457 (884) is linked to *two*
  outlines on 881, the soma's (107441) and a small process 4.5 µm away
  (365795, r 0.69 µm) that joins it, and the bar in the screenshot runs from
  the soma outline to a small c2628 circle about that far off — how Viking
  shows a link to an annotation on another section.

### MeshLab remeshing, as an option after any render (2026-09-18)

Becca Pfeiffer's suggestion of 2026-09-17, assessed then and built now.

- **More ▾ → MeshLab** in the render panel: *isotropic remesh* (Edge µm),
  *quadric decimation* (Keep) or *screened Poisson* (Depth), applied to the
  finished surface of any technique, cached like any other render option, and
  carried into every export (exports follow what is on screen). Render
  compare gains *Voxel remesh + MeshLab isotropic / quadric / Poisson*, so
  the error map and a Difference pane can say what each costs.
- **Measured through the new option** (voxel2 meshes; distance from the
  as-built surface; our disc metric; share of sliver triangles):

  | Cell, variant | Faces | From as-built | Surface→ann. | Ann.→surface | Slivers |
  |---|---|---|---|---|---|
  | c943 as built | 147,700 | – | 0.549 µm | 0.184 µm | 2.3 % |
  | c943 isotropic 0.25 µm | 10,916 | 0.014 µm | 0.558 | 0.185 | 0.9 % |
  | c943 isotropic 0.15 µm | 23,380 | 0.016 | 0.557 | 0.186 | 0.3 % |
  | c943 quadric to 25 % | 36,924 | 0.012 | 0.547 | 0.186 | 0.2 % |
  | c943 Poisson depth 9 | 179,970 | 0.017 | 0.553 | 0.185 | 11.5 % |
  | RC1 c606 as built | 400,000 | – | 0.744 | 0.294 | 3.6 % |
  | c606 isotropic 0.25 µm | 360,285 | 0.043 | 0.751 | 0.295 | 0.6 % |
  | c606 quadric to 25 % | 100,000 | 0.062 | 0.744 | 0.321 | 2.6 % |
  | c606 Poisson depth 9 | 93,504 | 0.097 | 0.811 | 0.377 | 11.3 % |
  | c606 Poisson depth 10 | 414,134 | 0.082 | 0.763 | 0.307 | 11.7 % |

  Same reading as on 2026-09-17: the gain is triangle quality and face
  count, never fidelity — that is the technique's. Isotropic is the one for
  Blender; quadric is a better Decimate; Poisson, the step applied to
  VikingMesh output, gains nothing on these meshes. In the app, c943 on
  isotropic: 147,700 → 10,916 faces, 8 s.
- **pymeshlab is GPL-3, so it is optional and never imported**: the
  `[meshlab]` extra, found with `find_spec`, run in a child process
  (`sbfsem.geometry._meshlab_worker`) that takes the mesh on stdin and returns
  it on stdout — nothing written to disk, so nothing new for the unit's
  `ProtectSystem=strict` (ground rule 10). A test asserts `pymeshlab` is not
  in `sys.modules`. Without it: the control is grayed out with the reason,
  `/api/build` reports `"meshlab": false`, and asking anyway is a 400 that
  says `pip install "sbfsem[meshlab]"`. A crash, a hang (600 s) or garbage
  from the child is a `MeshlabError` with the tail of its stderr, never a
  mesh.
- `deploy/bootstrap.sh` installs it on the server best effort (pymeshlab plus
  `libgl1` / `libopengl0`), proves it by running a mesh through the worker,
  and carries on either way; `SBFSEM_MESHLAB=0` skips it.

### Render compare shows the error it scores by (2026-09-18)

Asked for: a graphical view of the error between the rendered surface and
the annotations, the quantity render types are compared on.

- **Every technique pane has an *error* checkbox.** The surface is colored
  by each vertex's distance to the nearest annotation (the
  *surface→annotation* half of the score: unsupported surface lights up), and
  points along every annotation's rim are drawn through the surface, colored
  by their distance to it (the *annotation→surface* half: annotations the
  render failed to reach light up). Light gray agrees, amber is half the
  scale, red the scale and beyond. The legend carries the pane's own numbers.
  Same annotations, same surface samples and same distances as the numbers,
  kept per point instead of averaged (`meshdiff.deviation_map`; the rim
  layer's mean *is* `annotation_um`, pinned by a test), so the picture and
  the numbers cannot disagree.
- **One scale for all panes**, or the colors would not be comparable:
  automatic (the largest 98th percentile among the measured panes) or pinned
  from the box on any pane's color bar. Inferior c943, Voxel remesh orig
  beside Original: both 0.48 µm automatic; 0.300 / 0.067 µm and 0.313 /
  0.087 µm surface→annotation / annotation→surface. On both, the red is the
  stretch of axon between sparse annotations — which is where c943's 0.30
  comes from, and was not visible before.
- New endpoint `POST /api/neurons/{source}/{id}/mesh-deviation`.
- **The annotation deviation no longer takes three quarters of an hour on a
  closed-curve cell.** It tested every point against every edge of every
  outline: RPC1 c2628 (3,978 outlines, 1.44 M outline points) took 131 s for
  3,000 points, 44 minutes and 9 GB for the 60,000 a deviation uses — what
  made `sbfsem-measure` unusable on it on 2026-09-18. A point's distance to
  the nearest outline *vertex* bounds its answer from above, so outlines
  farther away than that in Z, or whose bounding box is, are skipped for that
  point; the bound tightens as outlines are measured. Same distances (max
  difference 9e-19 µm against the exhaustive version, which a test keeps as
  the definition): 3,000 points in 0.65 s, the mesh's 156,366 vertices in
  7.2 s. The other hog was testing all 1.44 M rim points for enclosure (70 of
  the remaining 77 s): above 100,000 rim points every k-th stands for the
  rest, in `annotation_exterior_um` alone — every other number still uses
  all of them and does not move. c2628's full deviation: about 12 s; its
  error map, 18 s and 12 MB.

### One color picker in every browser (2026-09-18)

A color swatch opened whatever the browser had: Chrome's small popup, which
closes on a click away, or in Firefox and Safari the macOS color window,
which stays until its close button is pressed. Asked for: the same behavior
everywhere, closing on a click away, and the wheel the macOS window has.

- **`colorpicker.js` replaces the browser's picker for every color input**:
  the nine there are (cell, wireframe, annotations, skeleton, synapse types,
  materials, gradient stops, the context menu's Change Color) and any added
  later, because it catches the click rather than being wired to each one.
  The inputs are untouched; it writes their value and fires `input` while
  dragging and `change` on closing, as a native picker does.
- **What it has**: hue/saturation wheel with a brightness slider, old and new
  color side by side (click the old to put it back), hex and R G B fields,
  the screen eyedropper where the browser offers one (Chrome, Edge), the cell
  palette, the colors in use, and swatches you save (**+**; kept in this
  browser, right-click to remove). Closes on a click anywhere else, Esc, or a
  window resize; arrow keys move the wheel marker.
- Checked on RPC1 c2628: a drag on the wheel recolors the surface live
  (`#e0643a` → `#3033e0` in the input, the state and the three.js material);
  put-back, palette, Esc and click-away behave; the context menu's throwaway
  input is removed on close (a native picker dismissed untouched used to
  leave it behind); the popup stays inside a 900 × 700 window. **Verified in
  Chromium only.** Cancelling the click is the standard way to stop a color
  input opening its picker and Firefox and Safari honor it for other input
  types, but neither was run here: the first Firefox session should confirm
  the macOS color window no longer appears.

### Toolbar, Display & context, and rings at opacity 1.00 (2026-09-18)

- **Full screen sits at the right end of the bottom bar**, last in the row
  and pushed right on whichever row the wrap leaves it; *Exit full screen*
  is the same button, so it is in the same place.
- **Display & context is two paragraphs shorter.** The standing notes under
  Materials ("Choosing a material gives it to the selected cells…") and
  Colormap ("Applies to cells rendered with Color by IPL depth") are gone and
  *Edit materials…* / *Edit gradients…* move up into their place. Resting
  the pointer on either for two seconds brings the text up beside it, over
  the render; the colormap one now also says what the map is read against
  (0 % at the INL border, 100 % at the GCL), what Levels, Invert and Show
  colorbar do, that nothing is rebuilt, and that saved gradients are shared.
  Same mechanism as the toolbar's help (`data-help`), with a per-control
  delay (`data-help-delay`) and side (`data-help-side`).
- **Annotation rings no longer change color at opacity 1.00.** Reported on
  RPC1 c2628: black rings over a 0.20 crimson surface were black at 0.95 and
  washed crimson at 1.00. At 1.00 the ring material became opaque, and
  three.js draws every opaque object before every translucent one whatever
  its `renderOrder`, so the surface was then blended over rings that are
  meant to be drawn *through* it. Measured over the rings' own pixels:
  rgb(5, 2, 3) at 0.95 and rgb(89, 25, 48) at 1.00 before; rgb(3, 1, 2) at
  1.00 now. Through-the-surface rings stay in the transparent pass at any
  opacity. **Nothing else has the jump**: the skeleton (90, 113, 52 at 0.95
  and 90, 118, 51 at 1.00), the synapses, the wireframe and rings with
  *Through the surface* off all test depth, so a surface in front of them
  tints them the same either side of 1.00.

### Viewpoint buttons keep what is in view; XZ2 and YZ2 (2026-09-18)

Asked: what XY1 and XY2 are, whether XZ and YZ can have the same pair, and
that a viewpoint button should turn the view without losing the content and
zoom on screen — only Reset view pulls back.

- **XY1 and XY2 are MATLAB's.** `RenderApp.m` has XY1 = `view(2)` (the section
  plane from +Z), XY2 = `view(0,-90)` (the same plane from −Z, mirrored), and
  one each of XZ (`view(0,0)`, from −Y) and YZ (`view(90,0)`, from +X). Those
  two are now **XZ1** and **YZ1**, and **XZ2** (from +Y) and **YZ2** (from
  −X) are new. Each tooltip says where it looks from and which way the axes
  run; the user guide has the table. The old names `xz` / `yz` still resolve.
- **A viewpoint button no longer re-frames the scene.** It used to fit the
  whole scene every time, so changing axis from a close-up threw the
  close-up away. Now the camera swings about the point on the view axis at
  the depth of what the viewport shows, and keeps its distance to it.
  Measured on RPC1 c2628 from a close-up 28.64 µm from the content (scene
  diagonal 61 µm): over all seven buttons in a row the content's center
  stays at the center of the picture (0.0000, 0.0000 in normalized device
  coordinates) and the distance stays 28.64 µm; after zooming in between
  presses the depth is measured again (21.82 µm) and kept. A press takes 3
  to 5 ms. Reset view is unchanged and is now the only thing that pulls
  back: Reset view, then a button, is the whole scene along that axis. The
  2D checkbox (down Z, orthographic) follows the same rule.
- **How "what is in view" is found**: the median depth of the surface
  vertices that project into the middle 70 % of the picture (20,000 per
  mesh, about a millisecond; skeletons and rings when no surface is drawn;
  hidden cells and Z-hidden stretches excluded). Tried first and dropped: a
  5 × 5 grid of rays — 15 to 35 ms each on c2628 with its rings drawn, so a
  time budget decided how many were cast and two presses disagreed by a
  micron; and a ray reports the front face, where a quarter turn wants the
  middle of the column being looked through. Also fixed on the way:
  re-measuring on every press crept outward (33.7 → 43.4 µm over seven
  presses), so presses with nothing moved in between reuse the pivot.
- Toolbar checked at 900, 1140, 1300 and 1920 px, light and dark: one row at
  1920, the seven buttons stay together when it wraps, no overflow.

### The pick readout and the navigation hint no longer overlap (2026-09-18)

Seen at a 900 × 700 window with RPC1 c2628 picked: "µm 38.19, 46.16, 87.44"
ran into "drag orbits", and the hint stood four lines tall.

- **The readout never shrinks under its own text.** The two overlays share
  the top of the render, and the readout's box was allowed to shrink to
  nothing while its fields do not break: at 900 px it was squeezed to 223 px
  around a 238 px field (171 px around 217 px before a pick), so the text
  hung 11 to 42 px over the hint. A longer volume name ("Inferior Monkey",
  +80 px a field) did the same at 1024 px. The box now stops at its widest
  field.
- **On a narrow render the hint folds into a "?"** at the top right; a click
  opens it under the readout across the full width (two lines at 900 px,
  where it was four beside the readout), another click closes it, and the
  view keys keep working after the click. It folds when the overlays have
  under 760 px to share — a window of about 1090 px with the cell list at its
  default width — and it is the render's width that decides, not the
  window's, so widening the cell list or going full screen is counted.
- Measured at 900, 1024, 1140, 1440 and 1920 px, light and dark, hint open
  and closed: no box intersects another and no field leaves its box; at 900 px
  the readout has 534 px (two lines, was three). From 1140 px up the layout is
  pixel for pixel what it was (318/480, 436/662, 626/952 px). Worst case
  checked: "Cone pedicles (cped) c12345  µm 123.45, 123.45, 123.45" holds
  399 px right at the fold and the hint takes the remaining 350 px.
- Nothing about the render, the wireframes or what the readout says changed.
- **The hint fits on one line at 1920 px.** It was 1037 px of text beside a
  681 px readout in 1590 px, so both wrapped to two lines. It now reads *drag
  orbit · right-drag pan · triple-click select · shift/ctrl/alt-drag
  roll/pitch/yaw · q/e roll · z/Z zoom · m reset · ⌘Z undo · c copy Viking*:
  814 px, every control still named. The three single-axis drags became one
  item (that is where 100 of the 223 px came from), "X Y Z downsample" left
  the `c` item (the field it copies is labeled *Viking* beside it), and the
  yaw drag is named by `alt`, which works on every platform; `⌘` still works
  and is in the user guide's table. At 1920 px both overlays are one line
  (25 px tall, was 45); the widest RPC1 readout tried (six-digit cell,
  three-digit µm, a 58.25 downsample: 761 px) still fits, with 3 px to spare.
  A Monkey-volume readout (862 px) still wraps both to two lines there: no
  wording that keeps all eleven controls reaches the 716 px that would take.
  At 1440 px the pair is 501/597 px (was 436/662), at 1140 px 364/434 px (was
  318/480); the folded layouts at 900 and 1024 px are unchanged. Light and
  dark, no overlaps.

### Deselecting, and a status line that no longer moves the render (2026-09-18)

Asked: "in the case of a selected annotation (or other), how does one
deselect it?" The answer was `Esc`, and it did not always work.

- **`Esc` deselects from anywhere on the render tab.** It was handled on the
  render canvas only, and choosing from the *Select* menu leaves the keyboard
  focus on a menu row that no longer exists, so after the usual way of
  selecting, `Esc` went nowhere until the render was clicked. It is handled
  by the page now (a menu first, then the selection; never while typing in a
  field), and the focus returns to the render after a choice, so the view
  keys work at once.
- **A click on empty space deselects**, as in every other 3D program; a drag
  from empty space still only orbits, and a click on a cell keeps the
  selection. **Right-click → *Deselect*** is in the cell's menu and on empty
  space. The status line says *Selection cleared*.
- **The pick readout names the selected annotation.** Asked: "does the
  Location ID and Viking XYZ in the upper left … show that ID?" Not reliably:
  each click of a triple click is an ordinary pick, so the readout held the
  annotation nearest the clicked surface point (within 5 µm — often a
  neighbor), and it did not change when another annotation was chosen from
  the *Select* menu or the ring had no surface behind it. Selecting an
  annotation now sets the readout to it — Location ID with its volume, and
  the µm and Viking X Y Z of the position Viking stores for it — so the ID
  click and `c` copy go to that annotation. Checked on RPC1 c2628: the pick
  said 133575 (section 1135); choosing 133351 from the menu gave *Location ID
  133351 (RPC1)*, Viking 16925 15422 1126, its stored 36.83, 33.56, 78.82 µm.
- **The status line is one line, always.** Found while testing the above: the
  150-character "Selected: …" message wrapped at 1,024 px, the top bar grew
  from 17 to 35 px of text, and the render moved down 23 px and shrank
  (559 → 535 px) the moment something was selected. Any long message did
  this. The line now ends in an ellipsis with the full text as its tooltip,
  the selection messages are half as long, and the bar is 44 px with a
  200-character message at 900 px, light or dark.

### Zoom that never stalls, triple-click selection, Hide above / Hide below (2026-09-18)

Three requests for the render window, and one fault found on the way.

- **Deep zoom no longer slows everything down.** Reported: "when I zoom in
  extremely far, the speed of the zoom decreases more and more … panning,
  rotation, and other operations become painfully slow. One has to zoom out
  again." Nothing was slow — RPC1 c2628 (636,246 triangles) held 60 frames a
  second throughout. The controls zoom by shrinking the distance to an
  invisible pivot 5 % a notch and pan in proportion to it, and the pivot need
  not be on anything: over 364 notches that distance went 25 µm → 0.0000007 µm
  and the step per notch 1.3 µm → 0.00000004 µm. "Not always" was whether the
  pivot lay in front of the surface being approached or behind it. Now the
  pivot is slid along the view axis to the depth of the surface under the
  pointer before a wheel step or a pan (the camera and the picture do not
  move: measured 7 × 10⁻¹⁴ µm and 0 rad). Same 364 notches: the working
  distance tracks the surface (22.7 vs 23.4 µm, 6.25 vs 6.36, 1.70 vs 1.73,
  0.46 vs 0.47), the step never falls below 0.0125 µm, and a pan press on a
  ruler collapsed to 0.001 µm puts it back at the surface's 89.15 µm. Over
  empty space zooming in holds its step (4.78 µm a notch for 60 notches)
  instead of shrinking against nothing; zooming out grows as before. The near
  plane follows the zoom (it was fixed at framing, 0.05 to 0.3 µm, and cut
  surfaces open on approach). Orthographic zoom, rotation, fly-to and the
  wireframes are untouched.
- **Left triple click selects what is under the pointer** — an annotation, a
  skeleton branch, a wireframe, a synapse type; never the surface — and
  lights it up (yellow with a glow; cyan on a yellow cell). Several
  candidates open a chooser whose rows preview the highlight. Matching is in
  screen space, within 6 px, so a one-pixel skeleton and a ring seen edge-on
  can be hit; opaque surfaces occlude, except annotations drawn through the
  surface. On c2628 (3,978 traced outlines, 1.6 million outline points) a
  triple click costs 15 ms on average, 42 ms at worst.
- **Hide above / Hide below a selected annotation, and Restore full render**,
  in the cell's right-click menu: two clipping planes on that cell's own
  materials, so it is instant, reversible and per cell; both together leave
  the slab between two sections. Stored in the volume's microns (the same
  annotations stay hidden through Flip Z and a volume offset), saved with the
  session and undo, ignored by exports, and clicks pass through the hidden
  part. A cell hidden entirely is restored from a right-click on empty space
  or from the cell list.
- **Fixed: every traced outline of a cell reported the cell's ID as its
  Location ID.** `GET …/closed-curves` filled `location_id` from the parent
  structure (c2628's 3,978 outlines all said 2628). It now carries each
  annotation's own ID, which the selection needs; nothing else read it.

### Traced surfaces sit on their annotations in Z (2026-09-18)

Reported on RPC1's Müller cell c2628: the rings and the skeleton stood off
the surface along Z, whatever technique was chosen.

- **A closed-curve surface is as tall as what was traced.** The volume
  stacked one slice per *traced* section, a section apart, so every skipped
  section moved everything above it down: 0 µm wrong at the bottom of the
  cell, the whole deficit at the top. c2628 is traced on 676 of the 754
  sections it spans, so its surface ended 5.46 µm below its top outline.
  MATLAB's `renderClosedCurveOutlines.m` does the same (one slice per unique
  Z, placed at `index + min(Z)`); it was ported faithfully and is now fixed
  rather than kept (DEVIATIONS §3.6a). Every technique showed it because a
  cell with outlines always loads on Hybrid or Closed curve volume, and the
  traced half of both is this volume. Rings, skeleton, picks and Viking
  coordinates were right all along; only the surface moves.
- **Skipped sections are interpolated, long holes stay open.** Two traced
  sections at most 1 µm apart are joined by shape-based interpolation
  (blended signed distance maps: an outline present on both sides morphs, one
  present on one side tapers off). A longer stretch is left open and the
  stack carries on at its true height; in a mixed cell that is where the
  discs take over. Surveyed over the 160 most-traced structures of the eight
  volumes: 82 % of the untraced runs are one or two sections, 93 % are under
  a micron. Knock-out test on Inferior c1178 (traced on all 127 sections):
  a section rebuilt from its neighbors overlaps the traced one by IoU 0.963
  for one missing section, 0.928 for five, 0.894 for ten; adjacent traced
  sections overlap each other by 0.945.
- **Measured, outline → surface distance, mean / 95th percentile, µm**
  (0.25 µm raster): RPC1 c2628 1.049 / 3.84 → 0.369 / 1.25; RPC1 c33379
  1.641 / 5.44 → 0.235 / 0.83; RC1 c9025 0.606 / 1.63 → 0.300 / 1.14;
  Temporal c162 1.443 / 3.96 → 0.075 / 0.16; RPC2 c2968, a bipolar cell
  traced at both ends with discs between, 30.2 / 53.8 → 0.467 / 2.79 (its
  terminal was drawn 54 µm from where it is). Inferior c1178, no skipped
  sections, is unchanged to the vertex. Only Inferior Monkey was free of it;
  the rabbit volumes had it on nearly every traced cell.
- **Cost**: RC2's vessel c1, the largest, 92 → 102 M voxels, 11.5 → 12.9 s,
  peak 2,478 → 2,572 MB; its surface now ends at 101.19 µm against outlines
  ending at 101.15 (was 92.37).
- **A branch untraced for a few sections is whole: Viking's links are
  followed.** Becca's point, relayed the same day: where the EM is bad the
  annotators skip the section and *link* the outline below to the one above.
  Checked in the OData and true: on c2628 location 144100 (section 1121)
  links to 144101 (1125), and 144119 (1142) to 144120 (1145). Over 18 cells
  in the eight volumes there are 1,597 closed-curve links that skip
  sections, every one 8 sections (0.56 µm) or less; only Inferior, Nasal and
  Cped had none. The whole-section rule above could not see 0 to 31 of them
  per cell (8 on c2628, 31 on RC1 c410), because *other* branches of the
  cell were traced on the skipped sections, so the section was not empty and
  the branch showed a slit a few sections tall. Each linked pair is now
  interpolated on its own, in a window just big enough for the two outlines:
  inside the 144100–144101 pair's box, sections 1122–1124 go from 0 pixels
  to 134 / 102 / 129 (the ends have 135 and 129); 1143–1144 go from 48 / 38
  to 217 / 202. c2628 gains 0.48 % of its voxels and 0.35 s; its largest
  piece is 98.0 % of the faces (the rest are hair-thin processes about a
  raster pixel wide). A linked pair is followed up to 5 µm; nothing seen is
  past 0.56.
- **Tested and dropped: sliding the two outlines onto a common centroid
  before blending.** Leaving a traced outline out of a linked chain and
  rebuilding it from its two neighbors, 1,500 chains on c2628: IoU against
  the traced outline 0.711 plain, 0.682 aligned (RC1 c410 0.698 / 0.676,
  RPC2 c774 0.788 / 0.772). These outlines change shape between sections
  more than they travel. Where two linked outlines do not overlap at all
  (2.6 % of those chains) the plain blend tapers to nothing half way, so a
  linked pair carries the nearer outline across instead: a link is never
  cut.
- **Missing links are rare, and are Viking's to fix.** An outline that ends
  upward facing, within a micron, an outline that ends downward and overlaps
  it by half: 5 on c2628 (all under 0.1 µm², smaller than a raster pixel), 0
  on RC1 c410, 2 on RC1 c9025, 2 on RPC1 c33379 — one of them real: locations
  198281 (section 862) and 198283 (864), 90 % overlap over 10.4 µm², no link.
  Nothing guesses at links here; a link added in Viking shows up on the next
  refresh.
- `GEOMETRY_VERSION` 3 → 5 over the two changes, so cached surfaces rebuild
  once. A saved `.json` workspace holds annotations, not surfaces, and needs
  nothing.
- Still true, and not part of this: an outline smaller than a raster pixel
  (c2968's topmost 1.2 µm, 0.06 to 0.10 µm² each at 0.25 µm) leaves no
  surface; a finer **Voxel size** shows it.

### Viking and SBFSEM-tools hand over to each other without a login page (2026-09-18)

James Anderson sent his plan for smoothing the two deep links. Most of it is
in his servers and in Viking; this is our half.

- **A link from Viking signs in silently.** A signed-out `/open` used to stop
  at our login page and wait for a click on *Sign in with Viking*. Viking's
  context menu now goes through the identity server first
  (`SbfsemOpen/Redirect`, live on his side), so the browser arrives holding a
  session there; `/open` — and only `/open` — now asks the identity server to
  reuse it (`prompt=none`) and lands in the render with nothing shown.
  Measured against his server: with no session it answers
  `error=login_required` in one redirect, no login page, and we fall back to
  our ordinary login page with the link intact and no error on it. A
  hand-made `login_required` callback is still a refusal, an abandoned
  handshake no longer rides in the cookie for an hour, and a silent sign-in
  that did not stick goes to the login page rather than looping. `/` is
  unchanged, so a built-in account still gets its form.
- **Open in Viking.** Right-click a cell → *Open in Viking* opens the volume
  in Viking at the annotation under the pointer (within 5 µm), else at the
  point as `x,y,z,downsample`; from the cell list, at the soma. It goes
  through our `/open-in-viking`, which speaks Viking's volume names
  (`NeitzInferiorMonkey` → `InferiorMonkey`), refuses the demo volume and
  volumes the account was not granted, and redirects to his
  `VikingLaunch/CreateCode?volumeName=&location=` in a tab of its own, so a
  sign-in page there never replaces the render.
  `SBFSEM_VIKING_LAUNCH_URL` moves it. `/api/volumes` carries `viking_name`.
  On the day this shipped his `CreateCode` answered HTTP 500 to every browser;
  we reported it with the request ID and he fixed it the same day (its
  `[Authorize]` listed the Bearer scheme first, whose forward selector
  returns an empty scheme name when there is no `Authorization` header, and
  that throws before any challenge). Re-measured signed out at 22:21 UTC:
  302 to his login page with `volumeName` and `location` kept on the
  `ReturnUrl`. He also confirmed the `:4001` sign-in cookie
  (`.AspNet.SharedVikingIdentity`) is the session `:5001` honors for
  `prompt=none`.
- **Open in Viking never opens Viking farther out than Viking's own
  default.** For a point that is no annotation we send the downsample our
  view corresponds to, and Viking applies it with no upper limit (read in
  `VikingMain.cs`: only a floor of 0.01; with none sent it starts at 32,
  which is what a launch by Location ID gets). Our whole-cell views measured
  717 to 1031: at 970 on RC2 (2.18 nm per pixel) a 1500-pixel Viking window
  would span 3.2 mm for a volume 0.25 mm across. The value is now capped at
  32, a field of about 105 µm; a closer view (8, say) is sent as it is, and
  the pick readout still shows and copies the true value.
  `SBFSEM_VIKING_LAUNCH_MAX_DOWNSAMPLE` moves the cap.

### Collaborator requests (2026-09-17)

Crystal Sigulinsky and Becca Pfeiffer sent a list after using the tool;
every item is answered here, in the user guide, or in the session notes.

- **Each browser tab keeps its own session.** Two tabs on different volumes
  used to share one saved session, so whichever tab reloaded came back as
  the other one. A tab's session is now keyed by an id in `sessionStorage`
  (a reload finds it, closing the tab forgets it), the shared slot is still
  written so a new tab starts from the last save, duplicated tabs detect
  the shared id over a `BroadcastChannel` and take a new one, and slots
  untouched for two weeks are swept.
- **Viking coordinates copy without commas.** The pick readout's Viking
  field and `c` now copy `X Y Z downsample`. Viking's Goto Location paste
  parser keeps digit-group separators inside a number, and `,` is that
  separator in a US locale, so `5120, 3810, 371` arrived as `5120,` and was
  refused. Typing or pasting into the field still accepts commas.
- **Annotations draw through the surface.** With *Show annotations* on, an
  opaque soma showed almost none of its rings: each ring sits on the
  annotated rim, which the smoothed surface encloses by a hair, and the
  top and bottom rings of a soma stack lie under its caps (RC1 c606, "the
  top of the soma is not being shown"). Rings are now drawn regardless of
  depth by default; **Through the surface** in the cell's Annotations
  section turns the old behavior back on. Meshes and wireframes are
  untouched.
- **Synapse types named as the volume names them.** The Analyses summary
  listed `Unknown 2 (PeriGJAdherens)` for a Viking type this tool has no
  name for; such rows now carry the Viking name (`PeriGJAdherens 2`). In
  the cell's Synapses section the Viking types that share one local name
  (every unmapped type is Unknown) are one row and one marker set instead
  of several rows toggling the same markers; the tooltip lists them.
- **The Analyses pane scrolls, and its cards fit any window.** The card
  grid had no `flex: 1; min-height: 0`, so cards below the fold were
  unreachable. Separately, the global no-wrap table rule let a card's
  key/value table grow past its card, where the next card painted over the
  values — on a 1140 px window the grid packed four 260 px cards and cut
  "1037 (Postsynapse)" to "(Postsynap" (Crystal's screenshot). Cards are
  now at least 340 px wide (one column below that), their tables wrap,
  rows are sized to their content, charts scale with their card, and the
  tab bar wraps on a narrow window. Checked at 900, 1140 and 1920 px in
  the light and dark themes.
- **Both linked-neurons tables sort by every column**, the *Synapses per
  partner* table included, and unsorted headings show `↕` so the feature is
  discoverable.
- **Every Morphology number has its definition** on hover and in a *How
  these are computed* block, including what the I:E ratio counts (ConvPost
  ÷ RibbonPost; gap junctions play no part) and what an unfinished branch
  is (a cell-body annotation with at most one link that is not tagged
  Terminal; Off Edge ends count).
- **Dendritic length and skeleton morphometrics.** New
  `sbfsem.analysis.dendrite.morphometrics` and
  `GET /api/neurons/{source}/{id}/morphometrics`: total cable length (3-D
  and in the section plane), dendritic length (soma links excluded),
  longest path from the soma, mean tip path, branch points, tips (with
  Terminal / Off Edge counts), fragments, soma annotations and extent. The
  Morphology card shows them; with several cells loaded a **Loaded cells**
  card lists every cell from every volume with all metrics, sortable, with
  a **.csv** download — the table for comparing dendritic length across
  volumes. Inferior Monkey c943: 105.8 µm of cable, 75.3 µm dendritic; RC1
  c606: 4,025 µm in 5 fragments.
- **Full screen reclaims the title bar and the cell list.** A *Full
  screen* button in the render toolbar and the `f` key use the Fullscreen
  API; the browser's own full screen (F11 on Windows and Linux; ⌃⌘F on
  macOS in Chrome, Edge and Safari, ⌘⇧F in Firefox) is detected too, through
  the `display-mode: fullscreen` media query or a viewport the size of the
  screen. In full screen the title bar goes, the status line floats over
  the right end of the tab strip, and the cell list folds away behind a
  *≡ Cells* button (its state is remembered), so the render gains the bar's
  height and the list's 300 px of width.
- **Volume offsets.** With cells from two or more volumes loaded, a
  *Volume offsets* group under Display & context gives every volume an X, Y,
  Z shift in microns, with *Side by side* (volumes along X, centered on the
  first, a gap of 15 % of the widest), *Align selected somas* (each other
  volume moved so its selected cell's soma sits on the first selected
  cell's) and *Reset*. Objects carry their volume, so a shift moves meshes,
  skeletons, annotations, synapse markers, boundary sheets and vessels
  together, while picks, Location IDs, Viking coordinates and exports stay
  in each volume's own frame; jumps to an annotation land on the shifted
  cell. Stored with the session and with saved workspaces. In passing, a
  pick on a Flip Z scene now reports the unmirrored Z.
- **Section thickness per volume.** Every cell's Z spacing already follows
  its own volume's live Viking `Scale` (Inferior 90 nm, Nasal 50, Temporal
  75, Cped 50, the four rabbit volumes 70); the user guide now lists them.
  The offline fallbacks for Temporal (70) and Cped (7.5 nm pixels, 90 nm
  sections) were the MATLAB values and are corrected to Viking's.
- **The SWC type column is explained and, from the app, plain.** The
  header now names the structure and volume, the units, the row order and
  the type codes present (`# TYPE_CODES 1 soma, 3 dendrite, 5 branch
  point, 6 end point`). The app's `.swc` links pass `swc_branch_types=false`
  so every neurite node is `3` dendrite, which is what today's SWC readers
  expect (they take 5 and 6 for custom types — the "what are types 5 and
  6?" question); the API and `write_swc` default to the MATLAB typing,
  now a `branch_types` switch.

### The yellow landing sphere is gone

- **No more yellow ball on the annotation you jumped to.** Every camera
  flight — a Viking "view in SBFSEM tools" link, a typed Location ID or
  X,Y,Z, the Analyses tab's *Show location on render* — used to drop a
  translucent yellow sphere on its destination and never remove it. Its
  radius was 6 % of the flight distance, and a deep link flies at
  whole-cell distance, so on a 400 µm cell it was a 24 µm ball drawn on top
  of the soma (reported by the user from James Anderson's new Viking
  context menu, 2026-09-17). The sphere is removed outright; the flight,
  the pick readout with the Location ID and the status line are unchanged,
  and the annotation sits at the center of the view when the flight lands.

### Deployment: the 4 vCPU / 16 GB instance

- **Production moves to a 4 vCPU / 16 GB / 320 GB Lightsail instance**
  (`sbfsem-web-upgrade`, static IP <server-ip>), the plan
  `docs/vm-upgrade.md` recommended. The unit file carries that document's
  sizing: `SBFSEM_MESH_WORKERS=4`, `SBFSEM_MESH_PROCESSES=4` (the process
  pool is on for the first time, so builds scale past two), 
  `SBFSEM_MESH_MEMORY_MB=9000`, `SBFSEM_MESH_CACHE_MB=65536`,
  `MemoryHigh=11000M`, `MemoryMax=13500M`. `deploy/redeploy.sh` and
  `deploy/status.sh` default to the new address. DNS moved on 2026-09-12;
  the old 2 vCPU box at <old-server-ip> is retired and must not be redeployed
  with these numbers.
- The OData/mesh cache, saved workspaces, the users file and session key,
  the Viking secrets file and the Let's Encrypt certificate were copied
  across, so nothing changes for signed-in users at cutover.

### The linked-neurons report is on the Analyses tab

- **`getAllLinkedNeurons` is a card on the Analyses tab.** One row per synapse
  of the selected cell: the partner neuron (blank when Viking has no link for
  it), its label, the synapse type and structure ID, the direction, and the
  synapse's position in microns — the MATLAB table's `SynapseXYZ`, one column
  per axis. The summary line counts synapses, linked ones, distinct partners
  and unlinked ones (Inferior Monkey c1178: 239 rows, 230 linked to 157
  partners, 9 unlinked). **Order** switches between the MATLAB function's
  ordering (by partner) and the one `getAllLinkedNeurons_sorted` (2025) wrote
  (by synapse type, label, partner, synapse); column headings sort, a filter
  box narrows, **.csv** and **.xlsx** download the table named with the cell
  and its volume, **↻ Viking** re-resolves the partners, and **Synapses per
  partner** collapses it to counts. Partner IDs are buttons that put the ID,
  with its volume, in the Structure ID box. API:
  `GET /api/neurons/{source}/{id}/linked-neurons` (`?order=neuron|type`,
  `?refresh=`) and the same path with `.csv` or `.xlsx`.
- `openpyxl` is a new dependency (the `.xlsx` writer).

### Connectivity tab: a stepped scale, pinned highlights, Graffinity's path list

- **The color scale is stepped**, as Graffinity's legend was: **Bins** sets
  the number of steps between 1 and the top, **Max** sets the top (blank
  follows the data; cells above a lower Max take the darkest step and the
  legend reads `112+`), and the legend under each table shows the steps with
  their boundaries. Both tables share the controls.
- **Clicking a cell pins its highlight.** The outline of the cells in the
  other table that share its paths used to vanish on mouse-out; it now stays
  until the same cell is clicked again, Escape, or **Clear selection** — so
  it can be screenshotted for a figure — and survives metric changes and
  regrouping.
- **The path list is grouped as Graffinity grouped it**: one row per
  sequence of cells with **Hops** and **Freq** (the distinct synapse-type
  combinations joining those cells), most frequent first, opening to the
  combinations under `Edge 1 … Edge n`, each opening to the structure IDs
  of every synapse. **List: Every path** keeps the flat one-line-per-path
  view.
- **Allow repeats** (under Limits) lets a cell appear twice in a path,
  Graffinity's own behavior, off by default — how a cell linked to itself
  shows up. API: `allow_repeats` on `POST /api/connectivity/query`.

### The Network tab builds one volume, names its cells and explains its colors

- **One network per volume.** Build network used to send every loaded cell
  to the server under the first cell's volume, a leftover from the
  single-volume days: with cells from two volumes loaded the build failed
  with "not loaded for …", and a cell whose ID also exists in the first
  volume would have been silently swapped for that volume's cell. The tab
  now has a **Volume** select listing the volumes with loaded cells and
  builds the cells of the chosen one; the request carries that volume, the
  summary names it, and clicking a node puts the ID *and* its volume in the
  Structure ID box. Loaded cells are outlined to tell them from partners.
- **Names** shows cell IDs, Viking labels, or both beside the nodes; the
  labels used to hide the IDs.
- **A legend** under the graph lists every link type the build found with
  its color and synapse count, and a checkbox per type leaves it out — the
  edges, weights and colors are recomputed from what remains, without a new
  request. Undirected links (gap junctions, adherens junctions, touches,
  unknown) are drawn dashed and without an arrowhead, since Viking records no
  direction for them; they used to get the same arrow as a ribbon synapse.
  An edge's color now follows the type with the most synapses on it rather
  than the alphabetically first. Hovering an edge lists its synapses by
  type; hovering a node gives its ID, label and degree. Min weight and Names
  redraw from the kept answer instead of asking Viking again.

### A Connectivity tab: Graffinity's overviews over Viking

- **The Connectivity tab implements the connectivity matrix and the
  intermediate node table of Kerzner et al., *Graffinity: Visualizing
  Connectivity in Large Graphs* (EuroVis 2017)**, the tool the Marc lab used
  on RC1, for every volume this tool opens. A query is a direction
  (downstream from the loaded cells, or upstream into them — the one a
  ganglion cell needs), a path length of 1 to 4, and a template of
  whole-string regular expressions: one over labels per node position and one
  over synapse types per hop. The anchors are the loaded cells of a volume or
  every cell whose label matches a pattern. The matrix shows start cells
  against end cells with a path count, shortest length or synapse count per
  cell on a linear or log color scale, grouped by label on demand with each
  group expandable; the node table ranks the neurons the paths pass through
  by (length, position); hovering either view outlines the other's cells that
  share paths, and clicking lists the paths with their synapse structure IDs.
  Matrix and paths download as `.csv`. Paths are simple — no neuron twice —
  which Graffinity's own search did not require; with undirected links, 157
  of c1178's 455 three-hop paths had bounced through c1178 itself.
- **Multi-hop queries never load a neuron.** Each hop is two batched OData
  requests — the `StructureLinks` of the frontier's cells by parent
  (`Source/ParentID in (…)`, which Viking's service accepts), then the labels
  of the cells they reach — and what was fetched stays in the server's memory
  for later queries. Measured 2026-09-11 for Inferior Monkey c1178: a two-hop
  upstream query fetched 158 neurons and answered in 1.7 s (35 paths from 31
  inputs; c23357, a diffuse amacrine cell, carried 15 of them), the repeat
  0.1 s. Caps on paths and on neurons expanded per hop (300) are exposed under
  **Limits**, and the status line names the one that bit. API:
  `POST /api/connectivity/query`, `GET /api/connectivity/{source}/graph`;
  library: `sbfsem.network.paths`.
- Nothing here is a port of the Graffinity source (AngularJS 1.5 and D3 3,
  whose README recommends re-implementing the techniques); the definitions
  follow the paper's sections 4.1 and 4.2, and the query grammar its
  client-only release (Zenodo 10.5281/zenodo.1422851).

## 2.2.0 — 2026-09-11

### Closed curves sit where they were traced

- **Closed-curve outlines were drawn up to 20 µm from the cell's discs.**
  Viking traces an outline in its section's own mosaic frame and registers
  disc centres into the volume frame; the outlines were never moved into the
  volume frame, so a soma traced as closed curves rendered beside its own
  dendrites (Inferior Monkey c1178: 18 µm away, with the disc annotations of
  the soma showing as rings around nothing). The other volumes were worse:
  Nasal Monkey's outlines sat 130 µm from their discs, RC1's 46 µm and RC2's
  86 µm at the median. The loader now takes Viking's own registered polygon
  (`VolumeShape`), which is served for every volume, and falls back to the
  mosaic outline translated by its annotation's own offset when it is not.
  Meshes cached before this change are rebuilt, and a cell file saved by an
  earlier version has its outlines moved when it is opened.
- **The measurement tool was already correcting for this**, so its deviation
  numbers for curve-traced cells described a mesh other than the one on
  screen. Both now see the same outlines.

### RC2 has its IPL boundaries

- **INL and GCL boundary surfaces, IPL-depth coloring and clipping now work in
  RC2.** The volume list still carried MATLAB's `hasBoundary` verdict, written
  before RC2 had boundary markers, so every request was refused with "RC2 has
  no IPL boundary markers" although Viking holds 128 INL-IPL and 117 IPL-GCL
  markers there. They are cached with the package like the other volumes'.
  `tools/cache_boundary_markers.py` writes such a cache for any volume; the
  older volumes' caches are the MATLAB parity fixtures and stay as they are
  (Viking has a handful more markers for each now). Cped, RPC1 and RPC2
  still have no markers in Viking.

### No wires through a traced soma

- **Hybrid no longer threads tie tubes through the closed-curve volume.** The
  disc half of a Hybrid build sees the cell's link graph cut wherever a traced
  run interrupts it, and its one-body step tied the discs on either side back
  together with wires — three on c1178: two straight through the soma, 11 and
  18 µm long, and one 7 µm along its base. Pieces that touch the traced
  volume are one body through it already, so the tie step is now told which
  pieces those are and lays no wire between two of them. Ties elsewhere in
  the arbor are unchanged, and disc-only cells have no traced volume to
  consult.

### Annotations show what was traced

- **"Disc annotations" is now "Annotations", and a closed curve is drawn as
  its outline** — a band along the traced polygon in its section plane —
  rather than as a circle of the radius Viking happens to store for it. Discs
  are rings, as before. Color, opacity and stroke apply to both, in the 3D
  view and in Compare panes.

### The view turns all the way over

- **Left-drag orbiting has no stops.** It used to halt at straight up and
  straight down — the orbit control measured elevation against a fixed pole
  and clamped it there. A plain drag now turns the whole view frame, as the
  arrow keys and single-axis drags already did, so rotation carries on for as
  long as you drag; the familiar glide at the end of a drag is kept. `m` sets
  the view upright again.

### IDs name their volume

- **The pick readout says which volume an ID belongs to** —
  `RC2 c74420`, `Location ID 769111 (RC2)` — and copying one says which volume
  to open in Viking. Structure and Location IDs are numbered per volume, so a
  bare number was being looked up in the wrong one: RC2's c74420 is a ganglion
  cell, Inferior Monkey's is a child structure of c19698.
- **Typing a Location ID only searches this volume's cells.** It used to
  search every loaded cell, so the same number in another volume could send
  the view somewhere unrelated.

### Open a volume from a link

- **`location=` lands on one annotation**: `/open?volume=RC2&cells=74420&location=769111`
  loads the cell and flies to that Location — what a Viking context menu on
  one annotation needs.

- **`/open?volume=RC1&cells=1178,5678`** — the deep link agreed with the
  Viking authors, so the Viking Identity site and Viking's own context menus
  can link straight into a render. `volume` is *Viking's* name for the volume
  and is translated here; ours works too, so a link copied out of the address
  bar keeps working. A signed-out visitor is sent through sign-in and lands
  back on the same link, query string and all. An unknown volume, one this
  tool cannot render, or one the account was not granted is explained on the
  page instead of showing an empty viewer.

### Sign in with Viking Identity

- **"Sign in with Viking"** on the login page. This site is now a
  confidential OpenID Connect client of the Viking Identity Server: the user
  signs in on Viking's own page, the code exchange happens server to server,
  and the tokens live in a server-side session — the browser holds only a
  random id in an httpOnly cookie. Endpoints come from the discovery
  document, never hard-coded.
- **Viking decides which volumes you see.** After sign-in the server asks the
  Permissions API for the volumes shared with that account and shows only
  those, refreshing every five minutes so a grant made in the Viking
  management site appears without signing out. Volumes Viking shares that
  this tool cannot render (`Zia`, `Wohl`, and about twenty more) are left
  out of the picker; the bundled demo volume has no Viking counterpart and
  is never gated.
- **The built-in login stays.** Both ways in work at once, so nobody with a
  local account is locked out. `sbfsem-users` is unchanged.
- **Off unless switched on.** With `SBFSEM_VIKING_AUTH` unset — every local
  checkout, the test suite, and any server that has not been configured — the
  application behaves exactly as it did. See
  [docs/viking-identity.md](docs/viking-identity.md).

### Operations and tooling

- **The app's own log lines reach the journal.** uvicorn configures only its
  own loggers, so every INFO line from this application had been dropped and
  only warnings surfaced; `configure_logging` fixes it (`SBFSEM_LOG_LEVEL`
  overrides). A Viking sign-in now leaves a readable trail: started, complete
  with the granted volumes, or failed with whether the handshake cookie
  came back.
- **Expired Viking sessions are swept** at startup and on every sign-in; the
  sweep existed but nothing called it.
- **`tools/rst_fix_tables.py` and `tools/rst_fix_headings.py`** size
  reStructuredText tables and heading rules from their content; reports to
  the Viking authors are validated with docutils before they go out.

### Sizing the VM

- **[docs/vm-upgrade.md](docs/vm-upgrade.md) now names the plan and answers
  the multi-user question.** The measured recommendation is unchanged —
  4 vCPU / 16 GB — but the doc says which Lightsail tab it is (General
  purpose, Dual-stack, $84/month) and shows why the other two ratios lose:
  compute-optimized gives 8 GB at 4 vCPU, and the worst case measured here
  is 6.7 GB. Ten to twenty users do not change the answer: four cores
  saturate at mean-build-seconds ÷ minutes-between-builds of 12, and the
  measured mixes land at 0.6 to 8, before job sharing and the mesh cache
  take their cut. What does cap that number is the single-tenant service,
  not the box. `SBFSEM_MESH_CACHE_MB` rises to 65,536 in the after-resize
  table, since the plan brings 320 GB of disk in place of 77 GB.

## 2.1.0 — 2026-09-09

### The pick readout talks to Viking both ways

- **Pick readout → Viking.** Clicking a render still names the point in
  microns and Viking coordinates; the Viking field now carries the
  **downsample** the view corresponds to (image pixels per screen pixel at
  that point), so a left click on it copies “X, Y, Z, downsample” ready for
  Viking's *Commands → Goto Location* (`c` does the same). A new **Location
  ID** field, after a separator, names the nearest annotation of the clicked
  cell (within 5 µm); a left click copies the ID for *Annotation → Goto
  Location ID*.
- **Viking → pick readout.** Right-click either field to type or paste one:
  a Viking location (`X, Y, Z` or `X, Y, Z, downsample`) or a Location ID,
  and Enter flies the view there — a downsample sets the zoom. A Location ID
  a loaded cell holds is answered from the cell; any other is looked up in
  Viking (`GET /api/volumes/{source}/locations/{id}`, 404 when unknown), the
  view goes there, and the status line names the cell it belongs to with a
  *Load* button when it is not loaded.

### Two published methods as pathways: the convolution surface and Ultraliser

- **Convolution surface** (Frontiers in Neuroinformatics 2022, "Robust
  quasi-uniform surface meshing of neuronal morphology using line
  skeleton-based progressive convolution approximation"): the paper's quartic
  kernel f(r) = (1 − r²/R²)², support R = 2d, is integrated in closed form
  along every skeleton segment with the weight 15TR⁴/16(R² − d²)^{5/2} that
  makes a straight neurite of radius d the T iso-surface; the fields are
  summed and contoured on the whole-cell block grid (`unify.py` gained a
  `sum` mode; `geometry/convolution.py` holds the kernels). Junctions and the
  soma blend crease-free — c118's trunk leaves its soma as a smooth trumpet —
  at the price of rounding the soma over two radii and tapering neurite
  ends: c106 mean deviation 0.276 µm against 0.092 for Voxel remesh, c118
  0.199 against 0.108. Section-by-section samples are merged into segments
  at least a quarter kernel radius long (the paper's elimination of trivial
  segments). Knob: **Kernel R/d** (2). The paper's sphere-deformation
  meshing is not reproduced.
- **Ultraliser (voxelized proxies)** (Abdellah et al., Briefings in
  Bioinformatics 2023): the Voxel remesh pieces, or an icosphere soma of the
  mean radius (**Soma proxy** = sphere, Ultraliser's own starting soma), are
  binarized to an inside/outside grid (`unify.py` `occupancy` mode — what
  conservative voxelization plus flood filling produces), contoured, then
  smoothed by Ultraliser's Laplacian-with-inflate step (`Mesh.smooth_inflate`;
  **Smoothing** 15 iterations, **Smooth λ** 0.5, **Inflate** 0.52, which
  holds volume to 1 % on a tube) and coarsened to the face cap. It reproduces
  Voxel remesh's solid to the metric's resolution (c106 0.092 vs 0.092 µm,
  c118 0.109 vs 0.108) with a faint ring texture from the binarized terraces.
  Dual marching cubes, the neurite-pulled soma and the MeshFix repair are not
  reproduced. Both pathways are in the Pathway menu, the toolbar picker, the
  compare tab, the API (`conv_support`, `ultra_soma`, `ultra_smooth`,
  `ultra_lambda`, `ultra_inflate`) and `sbfsem-measure`, and share the Fine
  voxel, Face cap and Tie gaps knobs with Voxel remesh.

### Voxel remesh is the default and one surface; a wider, denser cell list

- **Renamed and re-defaulted.** The one-surface pathway shipped earlier
  today as "Voxel remesh 2" is now simply **Voxel remesh** and the app's
  default for new browsers; the piece-assembled pathway is **Voxel remesh
  orig**. Option ids are unchanged (`voxel2`, `voxel`), so saved sessions,
  attached renders and technique defaults keep meaning what they meant;
  `sbfsem-measure` accepts `voxel_orig` as an alias. Hybrid keeps its disc
  half on Voxel remesh orig. The library and bare API still default to
  `original`.
- **Travelling disc stacks are tubes.** A run of stacked discs whose centers
  move sideways farther than the run is tall (and farther than its widest
  disc) is an oblique process annotated section by section, not a body; the
  loft made a slanted plate of it — the wedge with a shelf under it where
  c118's trunk leaves its soma (six 1.0–1.35 µm discs shifting 2.7 µm
  across 0.45 µm of height), a 1.6 µm process of c1178 running 14 µm
  horizontally. Voxel remesh now reads such runs as round cones
  (`TRAVEL_HEIGHT_RATIO` in `remesh.py`), so c118's trunk base is a round
  taper that merges into the soma. The disc metric moves the other way by
  a hair (c118 mean 0.102 → 0.108 µm, c1178 0.347 → 0.362): a tube's top
  and bottom sit a radius from the section circles that describe it, where
  the plate hugged them — the metric assumes the circles are horizontal
  sections of the body, which for an oblique process they are not. Voxel
  remesh orig is untouched, so its output is unchanged.
- **The cell list is denser and the panel resizable.** Drag the handle
  between the panel and the viewport to widen it (300 px minimum, kept per
  browser, double-click resets). A shut row is one line — chevron, eye,
  swatch, cell number, two-letter volume tag, refresh, select, unload — at
  about half the old height; an open row adds a second line with the volume
  name, the technique and the label. The accent rail follows the tree's
  indentation (row header, section heads, open section body) instead of
  running down the whole item, and the sections sit tighter without a font
  change. Under the list: Select all, Select none, a ↻ *Refresh all cached
  renders* button, *Clear all cells* (undoable), and the selection count
  centered beneath.

### Voxel remesh 2: the whole cell as one surface

- **A fifth pathway, Voxel remesh 2**, in the Pathway menu, the toolbar
  technique picker and the compare tab. Voxel remesh builds a cell from
  pieces — a marching-cubes envelope per soma-scale cluster, a ring tube per
  thin stretch, links, tie wires — and concatenates them, so a dendrite
  leaving the soma is a separate shell pushed into the envelope (c106 in
  Temporal Monkey: 27 topological components; plain to see with the
  wireframe or a translucent material). Voxel remesh 2 keeps the same
  cluster fields (lofted discs, Envelope σ, volume compensation) and adds
  every thin stretch as an exact round-cone field, links and coins as
  their own primitives, and ties stamped into the field, then contours the
  union **once** on a whole-cell grid at dendrite resolution: c106 is 1
  component, c1178 is 1 (299 before). The grid is evaluated in 32-voxel
  blocks that geometry actually touches and welded exactly along shared
  faces, so it is never materialized. Knobs: **Fine voxel** (0 = auto: two
  voxels across the thinnest 2 % of radii, ≥ 0.04 µm, coarsened to the
  triangle budget), **Face cap** (quadric decimation after smoothing,
  default 400,000, 0 = none) and **Junction fillet** (smooth-minimum radius
  where bodies meet, 0 = exact union). Measured: c106 2.3 s / 323k faces /
  384 MB against 0.3 s / 19k / 148 MB; c1178 5.8 s / 400k / 1,104 MB against
  4.2 s / 222k / 282 MB. The mesh's `meta` carries the voxel used, whether
  a budget coarsened it, the raw face count, blocks, ties and components.
- **The deviation metric learned to see buried surface.** Surface a render
  hides inside itself (a tube running on through the soma, a cap inside its
  parent tube) is invisible yet sits among annotations and scores ~0, so an
  assembled render dilutes its own mean — the c106 Voxel remesh mesh buries
  22 % of its area, c1178's 36 %, a single sheet none. `sbfsem-measure` now
  reports `ext` (surface the mesh does not enclose, by a signed ray-crossing
  count — parity would miscount a union of overlapping pieces), `annext`
  (rims the mesh does not enclose) and `hidden` (the buried share) beside
  the raw columns; `AnnotationDeviation` carries `exterior_um`,
  `hidden_fraction` and `annotation_exterior_um`, and
  `meshdiff.enclosed_points` is the point-in-mesh test behind them. On
  those, Voxel remesh and Voxel remesh 2 are within the metric's resolution
  of each other on c106 (exterior surface 0.077 vs 0.088 µm, exterior rims
  0.139 vs 0.123 µm); on c1178 Voxel remesh keeps a 0.06 µm edge on the
  area-weighted exterior surface while Voxel remesh 2 is closer to the disc
  rims in every radius class — see the user guide.
- **Leaner mesh internals**, from making voxel remesh 2 affordable: the
  smoothers apply their neighbor mean through `bincount` instead of building
  a sparse matrix with duplicates (same weights, a third of the memory on a
  two-million-face sheet); the winding test is chunked; the tie search
  works on subsamples of large pieces and refines the accepted ties locally
  (c1178's voxel remesh 2 tie pass went from 25 s to 0.7 s) and can be asked
  to tie touching pieces too; the voxel pathway's piece assembly is one
  shared function (`_assemble_pieces`) that the voxel, wrap and voxel2
  pathways all use, and `voxel_remesh_cell_fields` returns the cluster
  fields themselves (`SampledField`, with a tricubic `sample`).

### Materials per cell, a material editor, and gradients you can draw

- **Materials belong to cells now**, not to the whole view. Each cell's
  Surface section has a Material menu with ten finishes and `→ selected` /
  `→ all` to hand the finish on; the old global Material control in Display
  & context is gone (a saved session's global choice is applied to cells
  that had none of their own). The presets are physically based
  (three.js MeshPhysicalMaterial) and actually differ from one another:
  *Standard*, *Matte* (MATLAB's dull), *Plastic*, *Glossy* (MATLAB's shiny),
  *Metal* (reflects a procedural environment instead of showing its own
  color in the highlights — the old "metal" and "shiny" were the same Phong
  formula with different numbers), *Velvet* (the felt/fuzzy look: a sheen
  rim where the surface turns away, no hard highlight), *Clay*, *Glass*
  (transmission and refraction), *Glow* (self-lit in the cell color) and
  *Faceted*, which is what "flat" was: flat shading, kept because it shows
  every triangle and is the quickest way to judge a mesh's resolution. Each
  menu entry explains itself on hover. Lights were retuned for the new
  materials.
- **The Material menu in Display & context is always in reach**, above the
  editor rather than inside it, and works like the Map menu: choosing a
  material gives it to the selected cells (or every cell when none is
  selected) at once, with *Apply to selected / all cells* beside it. The
  list footer reads as two centered lines each: `12 of 12 / selected` and
  `Refresh all / renders`.
- **A material editor** (Display & context → Materials → *Edit materials…*)
  exposes the underlying properties — roughness, metalness, highlight,
  clearcoat, sheen, glow, reflections, transmission, refraction,
  iridescence, sheen and highlight colors, flat shading — with a live
  preview on the selected cells. *Save to library* stores it under a name
  on the server, where every user sees it on every Material menu; presets
  can be copied, custom entries deleted, and either applied to the selected
  cells or to all.
- **Gradients you can draw.** Under Colormap, *Edit gradients…* starts from
  any of the 18 MATLAB maps or a saved gradient, lets you move, recolor,
  add, remove, reverse and space the stops with a live preview on the
  depth-colored cells and the colorbar, and *Save to library* puts the
  gradient on the Map menu for everyone (starred), where a session
  remembers it.

### Docs

- **Sizing the VM** ([docs/vm-upgrade.md](docs/vm-upgrade.md)): what a
  bigger Lightsail instance would and would not speed up, the recommended
  plan, and the exact unit-file settings to change after resizing. The
  2026-09-09 session handoff is in `docs/context/`.

### Many cells at once: parallel loads, renders that stay cached, and cells that know when Viking moved on

- **Find results can be added in bulk.** Every match now lists with a
  checkbox; **Add all** loads the whole result and **Add selected** loads
  the ticked ones (clicking a row still loads that one cell). Results are
  no longer cut off at sixty.
- **Loads run side by side.** A label that names thirty cells used to load
  them one after another; now six are in flight at a time, the server no
  longer serializes Viking fetches behind one lock, and a session restore
  does the same. The per-request cap rises from 60 to 200 cells.
- **Mesh builds use more than one worker.** The build queue takes
  `SBFSEM_MESH_WORKERS` threads (two on the current 2-vCPU box) behind a
  memory gate: every build carries an estimated peak, and starts only when
  it fits under `SBFSEM_MESH_MEMORY_MB` beside what is already running, so a
  batch of small bipolar cells builds in parallel while a 2 GB curve volume
  runs alone. `SBFSEM_MESH_PROCESSES` moves the geometry step into child
  processes for a machine with more than two vCPUs, where threads stop
  paying (the GIL).
- **Built meshes are kept on disk** (`SBFSEM_CACHE_DIR/meshes`, pruned
  least-recently-used past `SBFSEM_MESH_CACHE_MB`) and keyed by the newest
  annotation edit the data was fetched with, so a redeploy or the thirteenth
  cell of a batch no longer rebuilds everything, and a refreshed cell can
  never be served its old surface.
- **Cells report when Viking has edited them.** Every load asks Viking for
  the cell's newest annotation and compares it with what the data carries;
  an edited cell gets an amber dot on its row and a lit ↻ button, the
  selection line counts them, and **Refresh all** (next to *None*)
  re-fetches every loaded cell. *Update from Viking* and the ↻ button now
  bypass the response cache — they were being answered from it, which
  meant an "update" could return the same stale annotations.
- **The "new version deployed" banner reaches sleeping and logged-out
  tabs.** The build check now also runs the moment a tab becomes visible or
  focused (browsers throttle a background tab's timers to once a minute
  and stop a sleeping tab's entirely), and `/api/build` answers without a
  login, so a tab whose session has expired still learns a redeploy
  happened instead of swallowing a login redirect on every poll.
- **Attached renders could not be saved in production.** The service's
  systemd hardening (`ProtectSystem=strict`) allowed writes only under the
  cache, saves and auth directories; *Attach render* wrote to a fourth,
  so every PUT answered 500. The unit now lists it, and the new shared
  library directory beside it.

### Measured renders, and a health report for the server

- **`sbfsem-measure`** builds a cell under any technique and prints the
  numbers a render claim needs: visual bodies (the detached-body detector
  from the 2026-08-30 session, now `sbfsem.geometry.meshdiff.visual_bodies`),
  faces, build time, peak memory (each build in its own process), and the
  surface's deviation from the annotations in both directions. `--json` and
  `--compare` give a before/after delta line per cell. c1178 voxel from the
  pinned cassette: 1 body, 221,564 faces, 4.1 s, 272 MB peak, 0.25 µm mean.
- **`deploy/status.sh`** is a read-only production report: build stamp,
  service state, memory against the cgroup ceilings and the kernel's
  pressure counters, loaded neurons, the service journal, nginx errors and a
  status-code histogram, optionally a py-spy stack of the worker.
- Project skills (`/ship`, `/measure`, `/prod`, `/handoff`) in
  `.claude/skills/` make those, the deploy sequence and the session handoff
  one command each; CLAUDE.md gained the three rules they enforce.

### The MATLAB colormaps

- **The Colormap menu is the MATLAB one.** All 18 maps of `RenderApp`
  (Spectral, Bone, CubicL, RdYlGn, Gray, Haxby, Hsv, Roma, Batlow, Hawaii,
  Devon, AntiJet, Parula, RedBlue, Viridis, StepSeq, Ametrine, Isolum) replace
  the previous eight generic ones, in the same order, and Spectral is the
  default as it was there. The colors are the tables MATLAB R2023b itself
  produced, captured under `tests/fixtures/capture/` and shipped in both the
  library (`sbfsem.util.colormaps`, which no longer needs matplotlib) and the
  app. Saved views that name a retired map still open: `stratify` becomes
  RedBlue, its MATLAB original; `jet` becomes AntiJet, as MATLAB read it.

- **Boundary sheets restore from the right volume.** Reloading a session
  saved on RC1 with the INL and GCL boundaries on brought back Inferior
  Monkey's INL over RC1 cells: the restore fired the context fetches before
  it had switched the volume, so the first request left for the default
  volume while the second saw the saved one, and the wrong sheet was then
  recorded as RC1's and never refetched. Restore and undo now set the volume
  first, and every context fetch pins the volume it was made for, discarding
  the result if the volume changed while it was in flight.

### Hybrid renders, and no more gateway timeouts

- **A new Hybrid (discs + curves) technique** unions the closed-curve volume
  with a Cylinder build of the disc annotations — the only method that shows
  every annotation of a structure traced with both kinds. The disc half
  honors the pathway and its knobs; the curve half honors Voxel size. Cells
  holding both kinds now load on Hybrid automatically; cells traced only as
  closed curves load on Closed curve volume (vessels rasterize at 1 µm,
  everything else at 0.25 µm). Attached renders and later edits still win.
- **Curve volumes build in float32, in place.** The isosurface pipeline
  promoted the raster to float64 and copied it at every step; on a ~145M
  voxel grid (RC2 c1 at a 1 µm raster) that peaked at several extra
  gigabytes, pushed the deployed service over its 2 GiB cgroup ceiling, and
  the kernel reclaim-stalled it at 94 % memory pressure — a 24 s build
  crawling at 0 % CPU for half an hour. Smoothing now computes straight
  into float32 (measured locally: 27 s, 2.5 GB whole-process peak), and the
  service ceiling rises to 2.6 GiB high / 3.3 GiB max on the 3.8 GB box.
- **Renders run as background jobs, so no build can hit the gateway
  timeout.** The app starts a build with one request, polls it cheaply (the
  busy line counts elapsed seconds), and collects the mesh whenever it
  finishes — the "— 504 — the server took too long" banner class is gone
  structurally, not just reworded. Identical concurrent requests share one
  build; unloading a cell abandons its job.

### Vessels and very large structures

- **Blood vessels load on the technique that can actually render them.** A
  Viking type-3 structure (e.g. RC2 `c1`, "Vessel JRB": 21,757 annotations,
  15,834 of them closed-curve outlines, spanning 661 × 731 × 1206 µm) is
  seeded with the Closed curve volume technique at a 1 µm raster — measured
  at ~25 s — instead of a disc-sweeping pathway that grinds past the
  gateway's five-minute limit and dies as a bare "504". An attached render,
  or any setting applied afterward, still wins.
- **Gateway errors read as sentences.** Over HTTP/2 the browser gets no
  status text, so a proxy timeout surfaced as "— 504 ." in the render-error
  banner. 502 and 504 now say what happened and what to try.

### Session restore

- **Restored sessions are healed onto techniques their cells can render.**
  A session saved before the annotation-aware seeding could carry Voxel
  remesh for a mixed structure like RC2 c1 and re-break on every restore —
  the recurring "c1 with Voxel remesh — 504" report. A restored cell whose
  stored technique is disc-only but whose annotations include traced
  outlines is re-seeded (Hybrid, or Closed curve volume) with a status
  note; stored Hybrid and Closed-curve choices are kept as saved.

### Removing cells

- **A cell removed mid-build can no longer leave a ghost mesh.** Unloading a
  cell while its mesh request was still in the server's queue let the reply
  re-add the mesh after the row was gone — an unremovable stray that was
  mistaken for another cell (reported 2026-08-31). Every await in the scene
  pipeline now re-checks that the cell is still loaded before drawing.
- **✕ works after a server restart.** Removing a cell the restarted server
  no longer had loaded failed with a 404 and left the row; the 404 is now
  treated as "already gone" and the row is removed.

### Loading cells

- **The Structure ID box and a new `.txt` import speak the Viking export
  portal's grammar** (jamesra/Viking, `Jotunn` branch): IDs, inclusive
  ranges (spaced dashes tolerated), and **label terms** — any entry with a
  letter loads every parent structure whose label contains it,
  case-insensitively. Entries separate on commas, semicolons, or new lines,
  never on spaces alone, so labels with spaces (`GC ON`) stay whole. Every
  label's matches and every unreadable token are named in the status line —
  input is never silently dropped. The same files the portal accepts can be
  posted through **Import…**, and everything the box accepted before still
  works. Label resolution follows every OData `@odata.nextLink`
  continuation, as all our OData reads have since the port began; all 32
  query shapes the app emits were re-verified against the updated OData
  interface (2026-08-31) on both a Neitz and a Marc volume.

### Volumes

- **The four Marc lab rabbit volumes are back**: RC1, RC2, RPC1 and RPC2, in
  the volume menu and the library (`validate_source` accepts the MATLAB
  aliases `marcrc1`, `r`, and so on). They are served from the same host as
  the Neitz volumes; MATLAB itself could never reach them (its
  `getServiceRoot` raised) and its offline scale fallback had the wrong
  section thickness — see DEVIATIONS §6.6.

### Viewport

- **Wheel zoom is aimed by the mouse pointer** (the Autodesk Fusion 360
  behavior): the camera dollies along the ray under the pointer, so an
  off-center pointer pulls that part of the scene toward screen center as
  you zoom in — the further from center, the more angled the zoom. Dead
  center it is a straight zoom, and `z`/`Z` remain centered.

### Render options

- **Out-of-range render parameters are clamped to the server's accepted
  range** everywhere options enter the app — typed into a number box (HTML
  `min`/`max` never stopped typing), restored from a saved session or
  technique default, or attached to a cell. Before this, a typed 0.1 in
  Cube size (floor 0.15) was rejected by the server, but the rejected
  options were already saved on the cell and came back on the next restore
  as "cells that no longer render" (the 2026-08-31 morning report). Apply
  also writes the clamped values back into the boxes, so what you see is
  what rendered.
- **Server validation errors read as sentences** in the render-error banner
  ("wrap_spacing_um: Input should be greater than or equal to 0.15") instead
  of raw JSON.

### Geometry

- **Far same-section jumps between thin annotations are links now, not
  tubes** (voxel, wrap, and adaptive pathways; `original` still sweeps them,
  MATLAB-faithful). c33 in NeitzCPED holds a 0.24 µm annotation linked
  50 µm across its own section: sweeping that out-and-back drew 14 % of the
  cell's surface through unannotated tissue (mean annotation deviation
  1.24 µm, max 20.6). Jumps whose disc rims part by ≥ 1.5 µm are cut; a
  connector wire is drawn only within the tie pass's 20 µm honesty bound,
  and an annotation stranded by its removed jumps renders as a coin where
  it was annotated. c33 voxel now measures 0.087 µm mean (max 1.27),
  wrap 0.157 µm.

### Render panel

- **The render parameters are now a horizontal strip** just above the bottom
  toolbar, instead of a vertical column over the viewport — and it holds to
  **one row**: the defaults actions, Rebuild all, Order, Clip IPL, and the
  wrap insurance knobs (Reject σ, Refits) folded into a compact **More ▾**
  menu at the end of the strip.
- **Defaults are per technique.** "Defaults to selected/all" no longer jumps
  everything back to Voxel remesh: it keeps the technique you are on and
  resets its knobs to that technique's defaults. **Save technique defaults**
  stores your own tuning per technique (per browser); **Forget saved**
  discards it; picking a technique in the toolbar quick-picker now applies
  that technique's full parameter set.
- **A failed render announces itself.** A cell that fails to build (empty
  mesh, bad parameter, server error) raises a red banner over the viewport
  naming the cell, the technique and settings it failed under, and why —
  instead of a 12px note in the status corner.

### Access control

- **Optional login.** When a users file exists (`sbfsem-users add NAME`
  creates it; see *Access control* in docs/deployment.md), every page and API
  route requires signing in; without one the app runs open exactly as before.
  Passwords are stored as salted PBKDF2 hashes, sessions are signed 30-day
  cookies, and adding or removing a user takes effect immediately — removing
  someone invalidates their existing session on their next request. The
  topbar shows who is signed in, with a **Sign out** link.
- **Invite links.** `sbfsem-users invite NAME` prints a one-time
  `/welcome?code=...` link (7-day default) where the person chooses their own
  password and is signed in on the spot — the administrator never has to know
  or transmit it. Codes are stored hashed and spent on first use; re-inviting
  an existing user doubles as a password reset.

### Volumes

- Removed the four Marc lab rabbit volumes (`RC1`, `RPC1`, `RC2`, `RPC2`).
- Volumes now carry a separate display name — **Inferior Monkey**, **Nasal
  Monkey**, **Temporal Monkey**, **Cped** — used everywhere the interface shows
  a volume. The canonical `name` is deliberately unchanged: it is the wire
  identifier in API paths, cache filenames, saved sessions and exported JSON,
  so renaming it would orphan existing data. Display names are accepted as
  input too, so a value from the UI round-trips.

### Synapse markers

- Synapses can be drawn as an **oval** aligned to the annotation's own axis.
  Viking stores each synapse as a `LINESTRING` — the segment the annotator drew
  — and its midpoint reproduces the node coordinate exactly, so the segment adds
  orientation the toolbox never used. `Neuron.get_synapse_axes` reads it and
  `synapse_ellipsoids` builds the marker; `circle` remains the default and is
  unchanged.

### Rendering

- **Render compare audit: a cell change can no longer leave stale
  Difference panes.** Five defects fixed. A failed measurement aborted the
  remaining Difference panes and left them silently showing the previous
  cell's map — each pane now fails alone, shows its error in place, and the
  rest continue. Switching cells now clears every Difference pane at build
  start (so a later failure can never resurrect the old cell), and the cell
  picker change itself dims the legends and says "press Compare". Pressing
  Compare mid-build was silently ignored — it now queues and runs when the
  current build finishes. Re-comparing the same cell keeps your camera
  instead of re-framing. And the cell picker updates the moment a cell
  loads, not only on tab entry. Server-side, each rendering's
  annotation-deviation is now cached per (cell, geometry options), so a
  re-Compare stops paying 15-40 s per Difference pane for unchanged
  settings.

- **Compare panes: numbered badges, live surface opacity, and honest stale
  legends.** Each pane header starts with its number — what a Difference
  pane's dropdowns and legend refer to — and gains an **α** input that sets
  the surface opacity live, so the disc annotations and wireframe show
  through the envelope. A Difference legend always names the panes it
  actually measured, and changing any setting dims it and stamps it "Out of
  date — press Compare to re-measure" instead of letting last build's
  numbers pass as current.

- **Difference panes now hold both renderings to the cell's own
  annotations.** A second legend line reports each source pane's mean
  absolute deviation from the discs (and any closed-curve outlines) — the
  closest thing to ground truth — alongside the existing mean |d| between
  the two surfaces. Measured in both directions so nothing hides: surface
  with no annotated support (a soma cap past the last annotated section, a
  cone sweep through unannotated tissue) and annotations the render failed
  to reach both score, always as absolute values that never cancel. The
  hover detail adds the direction split, p95/max, and an **unsupported
  volume** in µm³ (mean surface deviation × surface area). Closed-curve
  outlines are shifted from their mosaic frame into the registered volume
  frame before measuring (they were ~19 µm off on c1178). Pinned against
  analytic cylinders/spheres in the test suite; also in the mesh-diff API
  as `deviation_a`/`deviation_b`.

- **Your preferred render can now be the default, per browser or per cell.**
  **Set as startup default** (More ▾ menu) makes the current technique and
  parameters what the browser opens with and what newly loaded cells get;
  **Attach render to selected cell(s)** saves a cell's current render to the
  server so loading that cell anywhere starts it with those settings
  (`/render-prefs` API). Precedence, most specific first: restored session,
  attached render, startup default, app default.

- **One cell now renders as one visual body on the voxel and wrap pathways.**
  The pieces those pathways assemble could miss each other by a hair — a
  rescued stretch's boundary pair went unrendered, a tube's anchor could land
  outside a surface the Envelope blur pulled inward, and Viking holds
  same-cell branches nobody ever linked — leaving cells visibly in pieces
  (c1178 rendered as 8 detached bodies, its arbor 3.3 µm adrift of its soma;
  c118 as 4, c8232 as 3, c160 as 2). Any residual gap up to 20 µm is now
  closed with a thin 0.25 µm tie wire along the shortest surface-to-surface
  crossing; wider gaps stay honestly open and are logged. The ceiling is the
  **Tie gaps ≤** control in the render panel (`tie_um` in the API; 0
  disables). All six production-loaded cells now measure exactly one body,
  and c1178 is pinned as a regression test.

- **"Export wireframe" in the right-click menu.** The rendered wireframe as
  real data, in nine formats: OBJ line elements and PLY edge elements (import
  as edges in Blender), STL as thin printable rods (STL has no lines), SWC as
  the centerline skeleton, CSV/TSV edge tables (one row per edge with both
  endpoints in microns), NumPy `.npy` (an M×2×3 segment array), compressed
  `.npz` (vertices + edge indices), and HDF5. All carry the on-screen
  geometry options, so the exported wireframe matches the rendered one.

- **The "bubble" artifacts are gone from every modern pathway, measured by
  a disc-based metric** (surface distance outside the annotated discs —
  the ball-based metric could not see a hemisphere cap hiding inside its
  annotation's ball). Three fixes, verified on c1178, c4115 (both volumes)
  and c4010:
  - *Fat tube-fallback stretches are lofted, not swept.* A stretch the
    cluster field lost, or one just under the remesh threshold (r ≥ 1 µm),
    crumpled when swept — stacked-disc rings fold through each other and
    the cap reads as a ball half-buried in the soma. Each such stretch now
    gets its own small loft grid (43 stretches on c1178 alone).
  - *Same-section branch links lose their girth in adaptive, wrap and the
    tube fallback too*, matching the earlier voxel fix: split the sweep at
    the jump and connect at 0.75 µm. `original` still sweeps them,
    byte-faithful to MATLAB.
  - *Wrap honesty pass.* Tube samples outside the z-clamped capsule union
    (the vertical rings a laterally wandering soma stack sweeps a full
    radius below its lowest section) lose their vote, and isolated fat
    annotations are sampled as coins, not balls. On c1178 wrap dropped
    from 25,618 to 383 vertices >1.5 µm outside the discs (worst 6.8 →
    3.8 µm); on c4115 from 3,027 to 0 — the half-buried knob under its
    soma is gone. This also removes the apparent interpenetration of
    neighbouring cells: their annotations never overlapped (max 0.4 µm,
    thin dendrites), the inflated renders did.
  - Same-section overlapping fat discs now read as an in-plane slab in
    wrap, agreeing with the voxel pathway's disc model.
- **Wrap default Blend 2.5 → 2.0**, from a parameter sweep on c1178: 2.0
  is tighter everywhere measured, 3.5 smears the fit outward, and cube
  size 0.4 / reject 2 / refits 2 stay. The user guide has the sweep table.

- **Voxel remesh: same-section branch links no longer sweep sausages.** A
  segmentation row that jumps laterally between two same-section fat discs
  is a branch link, not a tube — but it was swept as a radius-thick capsule
  through unannotated tissue. On c4115 its underside was the "detached
  knob" reaching 2.70 µm below the lowest annotation (204 mesh vertices
  more than 1 µm outside every annotation); c1178 carried a 22 µm long,
  10.5 µm thick one through its soma (388 such vertices, worst 4.3 µm).
  Links are now drawn at attachment scale (0.75 µm) — the bodies stay
  visibly connected, and both cells now have **zero** vertices more than
  1 µm outside the annotations. Pinned by two new geometry tests.

- **Voxel remesh: soma size and phantom nodules fixed.** The smoothing blur
  no longer costs volume (the extraction level is Newton-adjusted to recover
  the pre-blur volume, now within ~0.1%), and a fat annotation the field
  loses (a stack thinner than a voxel, or blur-erased) renders as its honest
  flat disc instead of a full-radius capsule — the sphere-like nodules that
  protruded from somas are gone, and with them the "missing reach" that read
  as a smaller soma.
- **New experimental pathway: Wrap (cube fit).** The user-designed algorithm:
  axis-aligned cubes where the tube mesh has vertices, per-cube robust plane
  fits with σ-outlier rejection and refits, repeated coarse-to-fine, and the
  fitted implicit surface extracted as one outer envelope (interior fold
  walls are pruned via the z-clamped capsule union, which also serves as the
  fit's lower bound so junction noise cannot tear craters). Inherits the
  adaptive tube union's soma size. Cube size, blend reach, reject σ, and
  refit passes are all exposed in the toolbar.
- **Per-cell "Disc annotations"**: every cell can draw its raw Viking
  annotations as rings in their section planes, with color, opacity, and
  stroke width controls.
- **Cell panels reorganized as Surface / Wireframe / Disc annotations /
  Skeleton / Synapses** — each feature has its own section whose checkbox
  reveals its controls; the wireframe gains independent color and opacity.
- **Right-click context menu on rendered cells** — the RenderApp menu,
  ported: Update (re-fetch from Viking), Remove, Change Color, Change
  Transparency, Color by strata, Show Last Modified (flies to the
  annotation), Open GraphApp, Analysis, and Export (OBJ/STL/PLY/glB/DAE/
  SWC/JSON). A right CLICK opens it; right-DRAG still pans.
- **Camera roll**: q/e roll the view about the screen axis (with Shift: an
  exact 90°), Shift+drag rolls freely. The redundant w/a/s/d/q/e pan keys
  are gone — panning is right-drag.
- **Clip moved to the left column** under "General IPL options", and renders
  now always auto-update (the checkbox is gone).

- **The app now defaults to the recommended rendering: Voxel remesh with
  Envelope σ 0.5.** Newly loaded cells and the "Defaults to
  selected/all" buttons use it. The Python library and the bare mesh API keep
  Original (MATLAB) as their default, so the port stays parity-first.

- **"Defaults to selected" / "Defaults to all" buttons** reset cells to the
  default rendering (Cylinder, Original pathway, 1 pass, no decimation, no
  clip) and sync the toolbar to match. Per-cell display choices — color,
  opacity, depth coloring, wireframe, skeleton, synapses — are left alone.
  "Rebuild all" is distinct from "Apply to all" (it re-fetches under each
  cell's own settings instead of unifying them) and its help text now says so.

- **Voxel remesh is now cell-wide, one distance field per fat cluster.** A
  soma split across segmentation rows previously produced a stack of
  independent per-row envelopes — interpenetrating shells, flat "loaf" caps
  mid-soma, and rows mixing soma with thin dendrites silently falling back to
  folded tubes. All soma-scale annotations are now clustered across the whole
  cell and each cluster is one marching-cubes body; thin geometry always
  renders as tubes, anchored into the envelope. Faster too (c1178: 21 s →
  4 s), since thin dendrites no longer force fine grids.
- **Tube ends are capped** on the Adaptive ring + Taubin and Voxel remesh
  pathways. MATLAB displayed its patches double-sided, so gencyl's open pipe
  ends were never visible there; our viewer showed straight down the pipe.
  The Original pathway stays byte-faithful to MATLAB.
- **Ring detail's ceiling raised from 64 to 128 vertices per ring.** At the
  old cap every setting produced the identical clamped ring on a 10 µm soma,
  which made the control appear dead.

- **Voxel remesh now extracts the smooth outer envelope, not the literal disc
  stack.** A Gaussian is applied to the distance field before marching cubes
  (**Envelope σ**, default 0.5, 0 = literal), scaled by the body's radius so a
  10 µm soma's ~2 µm annotator radius steps smooth out while thin trunks keep
  a light touch. Disc stacks that span segmentation rows are bridged in
  z-order, so row boundaries no longer leave capped terraces mid-soma. An
  isolated soma-scale annotation between distant thin neighbors becomes a lens
  (its disc extruded half a section step) rather than a sphere sitting on the
  soma.
- **Ring detail** exposed for the adaptive pathway (target µm between ring
  vertices). Self-intersection of the tube methods is structural — no ring
  parameter can fix a swept tube folding through itself inside a soma; the
  voxel envelope is the answer there.

- **Voxel remesh no longer turns somas into amoebas.** The distance field read
  every annotation as a sphere; a 9 µm disc became a 9 µm ball bulging a full
  radius above and below its section, and the union of wandering balls was the
  lobed-blob artifact. Viking annotations are discs in the section plane, so
  runs of stacked discs (99% of the pairs inside a soma) are now *lofted* —
  the surface passes through each disc as drawn, with flat caps where a run
  ends — while genuine tube steps keep the capsule field, decided per
  consecutive pair. Soma faceting: ~3° (was 34–37° on the other pathways);
  a body now ends exactly at its annotated sections; analytic test shapes
  (cylinder, sphere-of-discs, lofted cone) reconstruct to under 1%. Also
  faster: c1178 5.3 s against the capsule field's 19 s. This supersedes the
  previous release's volume claims for this pathway, whose "analytic"
  benchmark shared the same sphere misreading.

- **Pathway** selects how a mesh is built and finished: **Original (MATLAB)**,
  **Adaptive ring + Taubin**, or **Voxel remesh**. Original is the default
  everywhere, in the library and the application — the previous release made
  adaptive+Taubin the default, which changed how every cell looked.
- **Voxel remesh**, new: thick segments are rebuilt from their signed distance
  field with marching cubes. Soma faceting drops from 37° to 0.8°. Validated
  against analytic volumes (cylinder and sphere, within 1%), and against the
  analytic lofted-cone volume of c1178's widest segment: 6,577 µm³ against
  6,542 exact, where the tube builders give 3,559 — under by 46%.
- Remeshing is applied only to segments at least 1.5 µm across. Doing every
  segment took 190 s and 2.9 M faces for c1178; the thick ones alone take 19 s
  and 735 k, for the same visible result.
- The disc-loft rewrite was adversarially reviewed by a 12-agent workflow that
  independently reproduced five defects before deployment: an invalid branch of
  the exact round-cone SDF when one endpoint ball contains the other (carved
  craters into somas; guarded, and such pairs are lofted anyway), same-z
  duplicate annotations re-inflating the amoeba (now lofted), dropped NaN
  annotations being bridged by fabricated tube (pairs now form only between
  originally-adjacent annotations), sub-voxel disc runs vanishing silently
  (kept as thin coins; neighbouring segments supply the rest of the body), and
  over-coarsened grids shattering long thin segments into beads (the remesh now
  declines and the tube builders take the segment).
- The distance field uses the exact round-cone form. The obvious
  distance-minus-interpolated-radius is only right where the radius changes
  slowly along a segment, which is precisely not what a soma does.

- **Taubin smoothing**, now the default, on both the Line3 and tube methods.
  The previous smoother is matGeom's `smoothMesh` — faithful to MATLAB, and a
  full-weight Laplacian that throws away 37% of a neuron's volume on its first
  pass, 96% by the tenth, while tearing the unwelded seams between tube
  segments apart by up to 4.9 µm. Taubin keeps 98% at two iterations. The old
  behaviour is kept as **Legacy (MATLAB)**.
- **Adaptive ring count.** `CIRCLE_POINTS` was a fixed 10 regardless of radius,
  making a 10.9 µm soma a 10-sided prism with 6.9 µm facets — the same vertex
  budget as a dendrite 62x thinner. Scaling it with the local radius drops soma
  faceting from 42° to 24°; with Taubin, to 20°. Defaults off in the library so
  the MATLAB-identical geometry the parity tests assert is unchanged, and on in
  the application.
- **Pipeline order** is selectable. Smoothing and decimation both run after
  generation and do not commute: at 30% decimation, smoothing first gives 26°
  faceting against 53° decimating first. Adaptive rings is deliberately not in
  this choice — it happens during generation, before either.
- Mesh cache keys now include these options, so two settings cannot share one
  cached mesh, and exports take the same options as the render on screen.

### Web interface

- **A technique picker in the render toolbar**, ganged to the disclosure
  arrow that opens the render panel (▲ collapsed, ▼ open). Collapsed,
  picking a technique applies it to the selected cells at once; open, it
  only sets the panel's dropdowns so a technique can be dialled in with its
  parameters first. It follows the panel both ways and reports a
  hand-tuned pair as *Custom…*.
- **Fixed: the view came loose from the volume's axes.** Three faults, all
  reachable from ordinary use of the single-axis rotations:
  - Arrow-key orbiting built its spherical in a hardcoded world-Z-up frame
    while the mouse orbited about `camera.up`, so once a roll or pitch had
    tilted the horizon the keys and the mouse turned the scene about two
    different poles. Both now go through the same viewport-axis rotation.
  - Flip Z mirrors the geometry through the scene group, but the XYZ
    indicator sat outside it and went on pointing +Z the old way — an axis
    marker lying about which way Z runs. It mirrors with the scene now.
  - Reset view did nothing at all when no cell was visible, leaving a
    rolled view rolled with no way out short of a reload; it now levels the
    horizon regardless.

- **The render toolbar is now a fixed row of view actions**, with everything
  else in two expandable panels above it: **Render options** (method,
  pathway, every parameter, the IPL clip, Apply/Defaults/Rebuild) and
  **Display & context**. Adding or removing a render knob no longer moves
  the buttons the hand already knows.
- **Named viewpoints** — XY1, XY2, XZ, YZ and 3D next to Reset view, each
  looking down one volume axis with a fixed up vector, so the same named
  view is reproducible between sessions.
- **Video recording.** Auto-rotate (turntable, tumble or roll) for a set
  duration and number of turns, or free recording while you orbit by hand.
  Quality (2.5–40 Mbps), frame rate and format are all settable; MP4 leads
  because a browser-written WebM carries no duration in its header. The
  turn is stepped from the wall clock, so a turntable returns exactly to
  its start and loops cleanly. Frames are pumped to the encoder explicitly
  rather than left to the compositor — an automatic capture of a WebGL
  canvas records a whole take of empty frames.
- **RenderApp "Plot" tab parity**, in the Display & context panel:
  - **Invert** (light viewport for figures), **Flip Z**, **2D**, and
    **Material** (default / shiny / dull / metal / flat), which survives the
    rebuild a settings change triggers.
  - **Colormaps** for IPL-depth coloring — stratify (the previous diverging
    default), parula, viridis, jet, hot, cool, bone, gray — with invert,
    **Levels** to quantize into discrete bands, and an optional colorbar.
    Changing any of them recolors in place with no server round trip.
  - **A typed viewpoint**: azimuth and elevation in MATLAB's
    `view(az, el)` convention plus distance, with Read view to capture the
    current angle. `-37.5 / 30` reproduces MATLAB's default 3-D view.
  - **Axis limits** as a live crop (six clipping planes), with Read, Clear
    and a **Hold** that stops a newly loaded cell from re-framing the view.
  - **A micron scale bar**, auto-rounding to 1/2/5 × a power of ten or
    pinned to a typed length, measured in the plane through the orbit
    target.
- **Volume context, as the MATLAB app drew it.** The fitted **INL** and
  **GCL** boundary surfaces (`GET /api/volumes/{source}/boundary/{layer}/mesh`)
  and every traced **blood vessel** (`GET /api/volumes/{source}/vessels/mesh`,
  Viking structure type 3). Context geometry is kept out of scene framing
  and out of picking, and shares one opacity slider. Vessels are decimated
  to 15% server-side: the full build is 880k triangles of smooth tube (a
  50 MB payload) that looks identical decimated.

- **100-step undo/redo** (⌘Z / Ctrl+Z, ⇧⌘Z / Ctrl+Y, or the Undo/Redo
  buttons). One history of everything: cells loaded and unloaded, colors,
  render and display settings, selection, the active tab, and the viewport —
  every finished camera move is a step of its own. Applied back by diffing,
  so undoing a camera move never rebuilds a mesh and an undone unload
  reloads from cache in well under a second.
- **Single-axis rotation.** Alongside shift-drag roll: **ctrl + left-drag**
  rotates only about the screen-horizontal axis, **⌘ + left-drag** (alt on
  Windows/Linux) only about the screen-vertical axis. The axes are the
  viewport's, not the volume's. Fixing this properly also fixed a
  long-standing subtlety: OrbitControls' orbit frame is now re-synced
  whenever the up vector changes (roll, single-axis, session restore), so
  rotations no longer drift (~2% per drag before).
- **Render compare uses fixed colors** — yellow surfaces, near-black
  (32,32,32) wireframes, blue (0,25,255) disc annotations in every pane, so
  the eye compares geometry rather than palette. Difference panes keep
  their distance map, on the surface and the wireframe alike.

- **Render compare tab.** One cell, side by side under 2–6 panes, each pane
  its own technique (Voxel remesh, Original, Adaptive + Taubin, Wrap, Tube)
  with its one defining knob (Envelope σ, ring detail, cube size) and its own
  surface / wireframe / disc-annotation overlays. The cameras are locked
  together: orbiting any pane orbits them all.
- **Difference panes measure, not just show.** A Difference pane renders
  pane A's mesh colored by its signed distance to pane B's surface — red
  outside, blue inside, on a diverging scale you can pin (±µm) or leave at
  the automatic 98th percentile — over the surface, the wireframe, or both.
  Computed server-side (`POST …/mesh-diff`): B's surface is sampled
  area-weighted and deterministically, A's vertices are measured against it
  through a k-d tree, and the legend reports mean |d|, RMS, p95 and max in
  microns alongside the measurement's own resolution (~sample spacing), so
  differences below it read as noise, not geometry. Verified against
  concentric analytic spheres in the test suite.

- **Open… / Save… are a real file browser.** Both dialogs show the folders
  pane beside the documents pane — sizes, dates and times, per-document
  delete, and delete for empty folders. Selecting a document in Open shows
  what is inside it (cells, volume, save time, whether a viewport was
  captured) before opening; double-click opens directly. In Save, clicking
  an existing document fills in its name and the button becomes
  **Overwrite**, so save-as and save-over are both explicit.
- **Capture current viewport** checkbox in the Save dialog (on by default).
  Checked, the document stores the camera position and zoom and opening it
  returns to exactly that viewpoint; unchecked, opening frames the cells.
  Workspace documents always carry every per-cell render and display
  setting — surface, wireframe, disc annotations, skeleton, per-type
  synapse settings — plus the toolbar controls.
- **Import… understands both JSON kinds.** A neuron export loads as a cell;
  a workspace document opens as a workspace, same as Open….
- **Synapses are always imported** — the "Import synapses" checkbox is
  gone. Markers start hidden on a freshly loaded cell (the counts are
  ready in its Synapses section); opening a saved workspace restores
  whatever was shown when it was saved.
- Removed the standing "Click a cell to open its settings…" note under the
  loaded list; the space now only speaks up when a re-render is pending.

- **Loaded-list tree polish.** The expand triangles are larger, an open
  cell's sections are indented further under their row, and the section rows
  (Surface, Wireframe, …) have more breathing room. The two stacked
  "Apply this cell to …" buttons are now a labelled pair — "Apply this
  cell's visualization to" over **N selected** / **all cells** side by side.
- **JSON group.** Import…, Open… and Save… live in one labelled JSON group
  box on a single row, instead of a dashed import strip above an unlabelled
  button row.

- **Save JSON… / Open…** store the current workspace — loaded cells, their
  colors and display settings, per-type synapse settings and the camera — in
  named folders on the server, under one confined directory. The annotations
  are not copied, so a saved workspace is a couple of kilobytes.
- Names are validated and the resolved path is re-checked against the base
  directory, since one regex is a typo away from a traversal. Quotas (100
  folders, 200 documents each, 5 MB per document, 200 MB total) are enforced,
  not advisory: with no authentication they are the only bound on what an
  anonymous caller can write. `ReadWritePaths` in the systemd unit had to be
  widened too, or `ProtectSystem=strict` would have failed every write.

- **Show surface**, per cell, independent of **Show wireframe**. They were
  mutually exclusive before — the wireframe was `material.wireframe` on the one
  mesh, so turning it on took the surface away. They are now separate children
  over a shared geometry (no extra geometry memory, one more draw call), so any
  combination works, including neither. Defaults per cell: surface on,
  wireframe off, skeleton off.

- **Render settings moved out of the sidebar** into a horizontal bar along the
  bottom of the 3D view, after Snapshot. The left column is now only about
  cells. The bar is one row on a normal display and wraps to two when narrow,
  rather than scrolling the Apply buttons off the right edge where nothing
  would say they exist.
- **Volume** moved from the top bar to the top of the sidebar.
- Control help is deferred: it appears on a deliberate ~1s hover and vanishes
  on leaving, instead of occupying a paragraph under every control. The
  build-cost estimate is a compact chip with its reasoning on hover.

- **Controls a method ignores are now grayed, with the reason.** Smoothing is
  discarded by the tube path and both smoothing and decimation are discarded by
  the closed-curve path, which never receives them — but all three were shown
  as live controls.
- **Build-time estimate.** The Render panel predicts how long rebuilding the
  selected cells will take on the server, from measured per-annotation rates,
  and warns past 30 s. Where the estimate is long it names the actual cause:
  Cylinder (Line3) is ~25x the work of Tube per annotation, and smoothing is
  not the expensive part despite looking like the obvious suspect.
- Plain-language help under Smoothing and Decimate.
- User-facing text, comments, documentation and identifiers converted from
  British to US spelling. MATLAB-captured ground-truth column names and
  filenames were deliberately left alone — they are recorded data.

- **Render settings are now per neuron.** The sidebar panel seeds newly loaded
  cells and is applied on demand via **Apply to selected** / **Apply to all**,
  so several neurons can share a scene under different methods. Each row in the
  Loaded list shows its method (`CYL` / `TUBE` / `CURVE`); clicking it loads
  that neuron's settings back into the panel. Exports follow the neuron's own
  method rather than whatever the panel currently reads.
- Documented right-drag panning in the viewport hint and the user guide. It
  already worked; nothing said so.
- **Sessions survive a restart.** Loaded neurons, colors, visibility,
  per-cell render settings, camera, active tab and viewport toggles are kept in
  `localStorage` and restored on load. A neuron that will no longer load is
  skipped and named rather than aborting the restore.
- **Redeploy notification.** Tabs poll the new `/api/build` every 20s and, when
  the version, asset hash or process instance changes, save the session and
  offer a reload. Replaces telling people to hard-refresh.
- **Per-cell display settings.** Each row in the Loaded list expands to its own
  panel: color by IPL depth (disabled with a note in volumes that have no
  boundary markers), color, opacity, skeleton, and synapses. Synapses are
  configured **per type** — every type on the cell gets its own visibility,
  shape, size, color and opacity, with a reset back to the cell defaults. **Apply to selected** / **Apply to all** copy them between cells, and
  **Auto-update renders** decides whether a change needing new server geometry
  re-renders at once or waits for Apply.
- **Load several cells at once.** The Structure ID box accepts lists and
  inclusive ranges (`5-10, 12, 1178`), loading sequentially and reporting any
  ids the volume does not have rather than stopping.
- Color by IPL depth moved entirely into each cell's panel; the duplicate in
  the Render panel is gone, since two controls for one setting could only
  disagree.
- **Jump to an annotation.** Right-click a row in the Annotations tab for *Show
  location on render*: it switches tabs, ensures the cell is visible and meshed,
  and flies the camera there over ~1.5s, choosing an approach direction by
  raycasting so the view does not end up inside the soma.

### Deployment

- **HTTPS at https://sbfsem-tools.com** via Let's Encrypt. `deploy/certbot-setup.sh`
  obtains the certificate using the **webroot** challenge rather than certbot's
  nginx plugin: the plugin rewrites the nginx site in place, which
  `bootstrap.sh` reinstalls from the repository on every deploy, so the plugin's
  work would be reverted at the next redeploy and the site would drop back to
  plain HTTP. `bootstrap.sh` now installs `nginx-sbfsem-tls.conf` automatically
  whenever a certificate exists, and the HTTP config otherwise — so a host that
  has never run certbot still comes up rather than failing `nginx -t`.
- The HTTPS redirect targets the canonical domain rather than `$host`, so a
  visitor arriving on the bare IP is sent to `https://sbfsem-tools.com`
  instead of `https://<old-server-ip>`, where no certificate can match and the
  browser shows a warning before anything loads. Paths are preserved.
- `deploy/nginx-sbfsem-tls.conf` is generated from the HTTP config by
  `deploy/render-nginx-tls.py`, so the proxy timeouts and gzip rules cannot
  drift between them.

- `deploy/redeploy.sh`: test, sync, install, restart, verify and restore in one
  command (~30s including the suite). Refuses to deploy a failing build,
  re-loads the neurons the server had open, and warns when a deploy shipped no
  asset change — the signature of a sync that silently did nothing.

### Fixes

- **The skeleton disappeared when a cell was made translucent.** `setStyle`
  applied the mesh's opacity to the skeleton, and a one-pixel line at 0.1
  opacity is invisible — precisely when the centerline is wanted. The skeleton
  now has its own color, width and opacity, untouched by the cell's styling.
- Skeleton **line width** is real, in microns: WebGL ignores
  `LineBasicMaterial.linewidth`, so any width above zero builds tube geometry
  rather than offering a control that does nothing. Width 0 keeps the cheap
  one-pixel line.
- **Show wireframe**, per cell — the surface as triangle edges rather than
  filled faces, which is how to see what Decimate did.

- Opacity is available while **Color by IPL depth** is on. Depth shading
  replaces a cell's color, not its transparency, but both controls were hidden
  together — so a depth-shaded cell could not be made translucent to see what
  was behind it.

- The visibility control is an **eye icon**, and the selection box moved to the
  right of the row, so the two are at opposite ends rather than adjacent and
  identical.
- **Unloading a cell is undoable for twelve seconds.** Spacing a destructive
  control away from its neighbors lowers the odds of a mis-click; it does not
  make one recoverable. The undo restores the cell's color, opacity and every
  per-type synapse override, none of which survive anywhere else.
- The eye button did not repaint when toggled: a checkbox updates itself, but
  `setVisible` emits a style event that repaints the scene and deliberately
  does not rebuild the list, so the icon has to be updated in place.

- **Selecting several cells fought with opening one.** Clicking a row both
  expanded it *and* reset the selection to that row, so the one workflow the
  Apply buttons exist for — copy cell B's settings onto A and C — was
  impossible: opening B cleared A and C. Selection is now an explicit **sel**
  checkbox that clicking the row never touches, beside a separate **show** box
  for visibility. Only one cell is expanded at a time.

- **Sliders stopped responding after the first movement.** Each `input` event
  ran a handler that re-rendered the whole loaded list, which replaced the very
  `<input>` element the pointer was holding and killed the drag. Changes that
  need the server are now debounced and the list is rebuilt only when its
  structure changes. (Not the render auto-update, which was the plausible
  suspect — the DOM rebuild was destroying the control.)
- **"Apply to selected" could not be aimed.** There was no multi-selection: the
  per-row checkbox controls visibility, and `selected` was a single focused
  cell, so "selected" never meant what the button implied. The list now has a
  real selection — click, ctrl/⌘-click, shift-click, Select all / None — kept
  separate from visibility, and every Apply action reports the count it will
  affect.
- A number box beside every slider, for values a 200-pixel track cannot
  address.
- `.cell-panel input[type="number"]` was more specific than `.numbox` and gave
  the new number boxes `width: 100%`, collapsing their own labels to zero width
  inside the flex row.

- Synapse **opacity had no visible effect** until something else forced a
  rebuild. three.js needs `material.needsUpdate` when `transparent` changes,
  because it selects the blending path and requires a shader recompile; setting
  `opacity` alone is a uniform update. The first opaque-to-translucent
  transition therefore changed the material and nothing on screen. It looked
  shape-dependent only because changing shape or size rebuilds the materials
  from scratch, so opacity applied at that moment landed on a fresh one. The
  same bug affected neuron mesh and skeleton opacity.
- **Unchecking "show synapses" left them on screen.** The refresh test fired
  only when a feature was switched *on*, so turning one off updated the state
  and never removed the objects. Hiding is also no longer queued behind Apply
  when auto-update is off, since removing something costs no server request.

- `setStyle` repainted a cell's synapse markers with the cell color, so the
  per-type Viking colors were destroyed the first time anyone touched the
  color swatch. Color and opacity now apply to the mesh and skeleton only;
  synapses have their own `setSynapseStyle`.
- The camera flight used `requestAnimationFrame`, which does not fire in a
  hidden document — a fly-to started or interrupted in a background tab left its
  promise pending and `controls.enabled` false, freezing the view permanently.
  It now completes immediately when the document is hidden.

- A camera saved before the scene was framed — possible while a large mesh was
  still building — was restored faithfully as position `[0,0,0]` looking at
  `[0,0,0]`, leaving a loaded neuron invisible with nothing reporting an error.
  `cameraState()` no longer serializes an unframed camera, and `restoreCamera()`
  rejects a degenerate, non-finite or far-off-scene viewpoint and re-frames
  instead.
- `deploy/sync.sh` no longer passes `--info=`, which macOS's bundled
  `openrsync` rejects; it detects the client and falls back to `--stats`.
- `deploy/bootstrap.sh` skips the apt step when prerequisites are already
  present and waits for the dpkg lock otherwise, so a redeploy is no longer
  broken by `unattended-upgrades`. Redeploys drop from ~90s to ~13s.
- The bootstrap health check went through nginx, so once TLS was on it saw the
  HTTP-to-HTTPS 301 — which `curl -f` reports as success — and would have
  declared the service healthy with the app down. It now queries the
  application port directly. `redeploy.sh` likewise talks to the app over SSH
  rather than the public URL, so it is unaffected by redirects or by port 443
  being closed.
- `mesh_object()` bypassed the mesh cache, so `/mesh.glb` and every binary
  export rebuilt the mesh from scratch (4.2s each). Now shares the render
  cache: 0.2-0.5s.

## 2.0.0 — Python port

The MATLAB toolbox is reimplemented in Python as two packages: `sbfsem`, a
headless analysis and rendering backend, and `sbfsem_web`, a FastAPI service with
a browser interface.

[`DEVIATIONS.md`](DEVIATIONS.md) is the authoritative record of what changed and
why. This is the summary.

### Validation

Ground truth was captured from **MATLAB R2023b** running the real toolbox against
the live Viking service (`tests/fixtures/capture/*.m`), and the port is asserted
against it offline in `tests/parity/test_matlab_ground_truth.py`.

Identical to MATLAB: node/edge/synapse tables across five neurons (bit-exact on
1,606 annotations, including the micron transform), closed-curve control points,
soma geometry, `RegularizeData3D` for all four interpolants (≤5e-11), the IPL
boundary surfaces (≤9 nm), `gencyl` grids (≤3e-14 µm), the `Line3` cylinder mesh
vertex-for-vertex (≤7e-15 µm), dendritic field hull area, and I:E counts.

Running against MATLAB also caught three defects that review alone had not: the
`nearest` interpolant rounded half-to-even where MATLAB rounds half-away-from-zero;
WKT rings kept their redundant closing vertex, giving every spline a doubled knot;
and `surf2patch` vertex ordering was row-major where MATLAB is column-major.

### Corrections that change results

Anything computed with the MATLAB version through these paths should be
recomputed.

- **IPL depth.** `util/micron2ipl.m` built the INL interpolation grid from the Y
  point vector on both axes. Measured: depth at the INL markers reads −0.0244
  where it must be 0, and the error reaches 6% of IPL depth on a probe grid. Every stratification number that flowed through it —
  `iplDepth`, `getSynapseStratification`, `singleDendriteStratification`,
  `clipMeshByStratification`, `getStrataCData`, the RenderApp histogram,
  `IPLDepthApp` — is affected. The `+ eps` that turned a zero-thickness IPL into
  a large finite number is gone too; it now yields NaN.
- **Tortuosity.** The 2-D and 3-D branches called each other's distance
  functions. Measured on a c1441 branch: MATLAB reports 2-D 13.30 / 3-D 2.17
  where the correct values are 11.69 / 2.47 — and MATLAB's 3-D value comes out
  below its 2-D value, which a correct pair never does.
- **Stratification histograms** reported left edges as bin centers, plotted right
  edges and reported the mode as a right edge. Measured on c1441: mode 0.129000
  against a true bin center of 0.097500, exactly half the 0.063000 bin width.
- **Dendrite segments** could span branch points, because the parent-linking step
  appended every remaining neighbor rather than the one the search came from.
  Measured: 4 of c943's 17 segments contain consecutive nodes that are not
  connected in the graph. Every length, diameter and tortuosity measured from
  such a segment was wrong.
- **Mitochondrial volume** squared the sum of radii instead of summing squared
  radii, with a spurious factor of two.
- **Closed-curve renders** never divided out the 100x rasterization factor, so
  they came back undersized in XY with the wrong aspect ratio.
- **Surface area and annotation sizes** counted synapse annotations as dendrite
  annotations, so their answers changed depending on whether synapses had been
  imported. Measured: 102.948 µm² against 81.251 µm² for c2542, a 27% inflation.
  `surfaceArea` also labeled microns squared as mm².
- **Soma detection** searched the whole node table, so an imported synapse
  annotation larger than the soma became the soma.
- **The "unique" synapse marker** used `Z == floor(median(Z))`, which selects no
  node for an even number of distinct sections and several when they tie.
- **Empty synapse queries** returned `[NaN NaN NaN]`, which defeated every
  `isempty` guard downstream and produced plausible distances to unrelated
  annotations.
- **`sem`** divided by the largest array dimension and counted NaNs.
- **Registration** derived offsets in one coordinate space and applied them in
  another for NeitzInferiorMonkey; `updateTransform` applied the offset twice to
  the lowest new section.
- **`vikingBasis`** measured its pixel distance after already translating one
  calibration point.
- **`ieRatio`** documented `numInh/numExc` but computed
  `numInh/(numInh+numExc)`. Both are reported now, separately named.

### Crashes and dead code, now working

`NeuronGraph` (never ran), `StructureTypes.isBoundaryMarker`, the COLLADA
exporter (rejected every neuron), `clipMeshByVertices`, `ConeOutline` (did not
load), `BloodVessel`, `Nucleolus`, `NeuronJSON` for any neuron with synapses,
`getSynapses` on a second call, offline mode, SWC segment typing, and
`GraphApp`'s annotation table, which called a class that does not exist anywhere
in the repository.

### New

- **OData pagination.** The MATLAB client never followed `@odata.nextLink`, so
  large collection queries were silently truncated.
- **Batched queries.** Synapse import, link resolution and label lookups were one
  request per item — hundreds per neuron. They are batched, with automatic
  fallback when a server rejects the compact filter form.
- **Web interface**: 3D renders, an interactive connectivity graph, stratification
  plots, annotation tables, analyses and exports, in the browser.
- **glTF/GLB export.**
- **JSON schema v2**, flat and versioned, with a reader for the MATLAB format.
- **Disconnected annotation fragments are reported** rather than silently
  measured as one neuron.
- **Recorded Viking responses and captured MATLAB output**, so every assertion in
  `NeuronTest.m`, `GraphTest.m` and `BoundaryTest.m` — and the numeric comparison
  against MATLAB itself — runs offline as a regression test.
- **Mesh face winding is normalized outward.** MATLAB's condensed mesh winds 15 of
  c943's 17 components inward and 2 outward, so its signed volume partly cancels
  (−90.123 µm³ against a true 91.727 µm³).

### Changed by decision

- **COLLADA `unit/@meter` is `1e-6`**, where the MATLAB class wrote `0.1` and the
  free function wrote `1`. This rescales every previously exported asset. Pass
  `meter=0.1` to reproduce the old output.
- **Closed-curve rasterization defaults to 0.05 µm/pixel** rather than MATLAB's
  implicit 0.01 µm.
- **Colormaps** are matplotlib equivalents; exact RGB values differ.
- The node column MATLAB called `Geometry` is `TypeCode`.
- Graphs are keyed by Viking location ID; the `nodeIDs` index array is gone.

### Not ported

`+sbfsem/+deprecated/`, `EntityType` (an empty stub), `exportSWC.m` (dead code),
`getPresynapticNeurons.m` (a name collision), `lib/MarchingCubes.m` and
`lib/SurfaceSmooth.m` (vendored but unreferenced), `Primitives` (VTK cell lists
nothing consumed), and everything that drove a MATLAB figure handle — the
frontend covers that.
