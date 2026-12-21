# Project Confluence Public

## Commit Messages

Use an English title and description for every commit. Write a concise, single-line title starting with a capitalized imperative verb. Name the specific change and omit type prefixes and the final period.

Leave one blank line after the title. Write the description as consecutive English bullet points, one per line, with no headings or blank lines between bullets. Start each line with `- ` followed by a capitalized imperative verb and end it with a period. Describe one distinct change per bullet. Include only work in this commit and verified results. If supplied wording conflicts with the diff, flag the discrepancy before committing.

## Repository language

Use English for all new or updated files published to GitHub. This includes documentation, code comments, interface text, diagnostics, examples, generated text and labels in screenshots or other media. Check the staged files before pushing. If a generated file contains non-English text, correct the source and regenerate the file. Preserve identifiers and paths required for compatibility.

## Blender tool licensing

Keep the two GPL-3.0-or-later grants separate. Wall Kit covers its Python add-on, six bundled JSON presets, Python packager and Python tests. The railing grant covers only `Tools/Blender/Railings/build_railing.py`. Keep the rest of the project outside these grants. Review each new tool's license and dependencies before publication.

When syncing production changes, preserve the public SPDX and copyright notices, both COPYING files, Wall Kit's license check and the railing script's explicit output directory requirement. Before distribution, verify the complete GNU GPL v3 text inside each ZIP and check its contents against the reviewed public source.

## Building Configurator

Publish only English documentation and reviewed demonstration media for the Building Configurator. Keep its source, runnable offline application, Unreal Editor adapter, private fixtures and integration records out of this repository. Any future release of the configurator requires separate authorization.
