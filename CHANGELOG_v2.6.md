# AngelTune v2.6 | Seasonal Events & Stability

## Seasonal progress

- Open Events from Home or the tab bar. Collapse either event and use Show Details to inspect saved quest IDs.
- Christmas covers 25 snow pal hats, 32 presents and 9 reindeer. Halloween includes a dedicated bar for all 131 Jack-o'-lanterns and a separate Treasure status.
- Green bars mark collection targets. Check marks show quests that Tower Unite has marked complete.
- Refresh events reads the latest saved progress without discarding pending editor changes. The timestamp shows when AngelTune last read the file.

## Config handling

- AngelTune checks pending files for external changes before saving and compares each file again just before replacing it.
- Config writes use temporary files in the same folder. Backup names stay unique even when several are made within a second.
- Reload and file selection now warn about unsaved edits. Failed loads clear stale values and file targets.
- Missing numeric settings no longer block edits to other settings.
