# Y Llyfr Du v0.7

Replace the repository-root files with this whole package (including hidden .github).
GitHub Desktop: commit and push. On GitHub.com, Actions → Update Y Llyfr Du feeds → Run workflow can trigger the first refresh. GitHub Pages serves index.html; the site also reads the latest disasters.json from the public main branch so a bot commit does not need a Pages rebuild.

The scheduled job runs four times daily (UTC); the Welsh daily audio is generated once per Auckland calendar day. The archive rotates when the feeds lack a matching disaster title. Podcast and YouTube playback use the original publishers' services. Injuries and gossip are news headlines, not official injury registers or verified claims. Open Matchday covers five clubs, not Wales; the standings column is percentage of recorded league matches lost.

Voice: Bangor University Welsh Piper model (CC0), speaker 2. Synthetic Welsh, not a Ceredigion accent.
