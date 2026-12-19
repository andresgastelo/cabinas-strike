# Visual Build Verification

## Show the real thing early

- Build one representative screen, character or scene with real finished assets, modeled, textured and animated where the build calls for them, before building breadth, and show the user a screenshot of it before claiming progress.

- Treat placeholder shapes, untextured primitives and spec lists as scaffolding, never as visual progress, and say so plainly when that is all that exists.

- Capture screenshots from the running build at the size and settings the user will use, not from an editor preview that hides scaling, scrolling and lighting problems.

## Check against the reference

- Put the screenshot beside the user's reference, such as a photo, map or the product it should resemble, and list the visible differences in layout, proportions, labels and geography before fixing anything.

- Walk every screen the user must use and confirm each control is reachable without resizing the window, including content below the fold and the scroll controls that reveal it.

- Verify the build on every platform the user ships to, and confirm an update actually reaches an installed copy through its own update path before announcing a release.

- Read the user's reaction to the picture as the verdict. When they say it does not look right, own the specific gap and rebuild the assets rather than defending the version number.

## Report what is proven

- Send the picture with the update, and separate what the screenshot proves from what is still unbuilt, untested or waiting on another tool or agent.

- Keep a changelog entry per release that names the visible change, so the user can match what they see to what shipped.

## Available connectors

- [GitHub](/opt/hatch/connectors/github/CONNECTOR.md) for releases, changelogs and the update path an installed copy checks.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Use openly licensed or user supplied assets when hand built ones keep missing the reference, and check the license before shipping them.

- Ask the user to mark up one screenshot with what is wrong when words keep missing, because one annotated picture settles arguments a spec list cannot.
