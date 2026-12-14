#  ENEMY TYPES
# Each type uses the SAME state machine. Only these numbers differ.
# Changing numbers here changes personality, with no new code needed.

SPIDER = {
    "name": "Spider",
    "color": (200, 60, 60),
    "size": 36,
    "max_hp": 100,

    #  PERSONALITY
    "idle_state": "Wander",   # what it does when it has nothing to do
    "attack_style": "melee",

    #  MOVEMENT
    "wander_speed": 1.2,
    "chase_speed": 2.6,
    "flee_speed": 2.2,

    #  PERCEPTION
    "vision_range": 230,
    "vision_angle": 110,
    "hearing_range": 70,

    #  MEMORY
    "give_up_time": 240,
    "search_time": 300,

    #  ATTACK
    "attack_range": 50,
    "attack_damage": 12,
    "attack_windup": 20,
    "attack_cooldown": 40,

    #  FLEE (hysteresis: start below 30%, stop above 60%)
    "flee_below": 0.30,
    "recover_above": 0.60,
    "safe_distance": 220,
    "regen_rate": 0.15,
    "cornered_range": 70,
    #  GROUP
    "alert_radius": 250,      # allies within this distance are alerted
}


PIG_FOLK = {
    "name": "PigFolk",
    "color": (230, 150, 170),
    "hidden_color": (95, 65, 80),   # darker color while hiding in Ambush
    "size": 36,
    "max_hp": 70,

    #  PERSONALITY
    "idle_state": "Ambush",
    "attack_style": "ranged",

    #  MOVEMENT
    "wander_speed": 1.0,
    "chase_speed": 2.0,
    "flee_speed": 2.6,
    "kite_speed": 1.8,        # speed when backing away while shooting

    #  PERCEPTION (sharp eyes, poor hearing)
    "vision_range": 300,
    "vision_angle": 140,
    "hearing_range": 50,

    #  MEMORY (less patient than the spider)
    "give_up_time": 180,
    "search_time": 180,

    #  ATTACK (ranged)
    "attack_range": 260,      # starts shooting at this distance
    "attack_damage": 10,
    "attack_windup": 30,
    "attack_cooldown": 45,
    "keep_away": 150,         # backs off if the player gets closer than this
    "projectile_speed": 6,
    "aim_lead": 1.0,          # 1.0 = full prediction, 0.0 = aims at current position

    #  FLEE (more cowardly: start below 40%, stop above 70%)
    "flee_below": 0.40,
    "recover_above": 0.70,
    "safe_distance": 260,
    "regen_rate": 0.12,
    "cornered_range": 60,
    #  GROUP
    "alert_radius": 250,      # allies within this distance are alerted
}