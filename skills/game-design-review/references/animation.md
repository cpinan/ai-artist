# Animation

- [S gamedeveloper-12] Squash and stretch preserves volume.
- [S gamedeveloper-12] Anticipation: too little feels weightless, too long feels unresponsive. Enemy telegraphs longer than player wind-ups.
- [S gamedeveloper-12] Player regains control before follow-through ends.
- [S gamedeveloper-12] Exaggeration level consistent across the project.
- [S gameanalytics] Appearing UI eases out (decelerates into place).
- [H] No linear tweens on things with weight. Constant motion (conveyor, projectile) may be linear.
- [H] Every state has a transition: idle, move, jump/fall/land, attack, hurt, death. A sprite popping between states is a finding.
- [H] Feet match ground speed (no sliding).
- [H] Idle screens are alive: idle loop, foliage, water, background drift. [S gameanalytics: wind/sine motion]
- [H] UI transitions about 150 to 300 ms; menus never block input longer than that.
