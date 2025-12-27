"""
Main application for the Rissy Campaign Studio – Petersgate Edition.

This Flask app powers a database‑driven Dungeons & Dragons companion
site. It serves as a living campaign reference and gameplay tool for
players and the Dungeon Master. The design emphasizes a dark,
cosmic aesthetic with golden accents inspired by modern fantasy
dashboards.  All data (NPCs, Locations, Quests, Sessions, Items,
Spells, Players and Playbooks) is stored in an SQLite database
created on first run.  Sample content is seeded if the database is
empty to demonstrate the features.

The structure mirrors the previous stages of this project but has
been simplified and rebuilt from scratch for this stage.  Routes are
provided to list entries, view details, and create new records.  A
playbook system outlines the acts and guidance for each quest.
Quest progress can be updated from the quest detail page.  The
Dashboard shows key statistics and recent entries.  Templates are
rendered via Jinja2 and stored under ``templates/``.
"""

import os
import sqlite3
from datetime import datetime
from flask import Flask, g, render_template, request, redirect, url_for


### Database helpers

DATABASE = os.path.join(os.path.dirname(__file__), 'data', 'dnd_world.db')


def get_db():
    """Return a connection to the SQLite database stored on disk.

    Connections are cached on the Flask ``g`` object for reuse
    within the same request.  Connection rows are returned as
    dictionaries for easier template rendering.
    """
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db


def query_db(query, args=(), one=False):
    """Query the database and return a list of Row objects.

    ``one`` may be set to True to return a single row.  If the
    query returns no results, ``None`` is returned when ``one`` is
    True, otherwise an empty list is returned.
    """
    cur = get_db().execute(query, args)
    rv = cur.fetchall()
    cur.close()
    return (rv[0] if rv else None) if one else rv


def execute_db(query, args=()):
    """Execute a write operation against the database.

    Commits immediately and returns the last inserted row ID.
    """
    db = get_db()
    cur = db.execute(query, args)
    db.commit()
    return cur.lastrowid


def init_db():
    """Create database tables if they do not exist and seed sample data.

    This function is idempotent: running it repeatedly will not
    duplicate sample entries.  It is invoked when the app first
    imports to guarantee the schema is present regardless of how
    Flask is started.
    """
    # Ensure the data directory exists
    data_dir = os.path.join(os.path.dirname(__file__), 'data')
    os.makedirs(data_dir, exist_ok=True)
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()
    # Create tables
    c.executescript(
        """
        CREATE TABLE IF NOT EXISTS npcs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            role TEXT,
            description TEXT,
            image TEXT
        );
        CREATE TABLE IF NOT EXISTS locations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            region TEXT,
            description TEXT,
            image TEXT
        );
        CREATE TABLE IF NOT EXISTS quests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            status TEXT,
            summary TEXT,
            image TEXT
        );
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            session_date TEXT,
            summary TEXT
        );
        CREATE TABLE IF NOT EXISTS players (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            role TEXT,
            description TEXT,
            image TEXT
        );
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            type TEXT,
            description TEXT,
            value TEXT,
            image TEXT
        );
        CREATE TABLE IF NOT EXISTS spells (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            level TEXT,
            description TEXT,
            image TEXT
        );
        CREATE TABLE IF NOT EXISTS playbooks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quest_id INTEGER,
            act_title TEXT,
            content TEXT,
            FOREIGN KEY (quest_id) REFERENCES quests(id)
        );
        """
    )
    conn.commit()
    # Seed sample data only if tables are empty
    # NPCs – insert if empty, otherwise update missing images
    sample_npcs = [
        ('Brigand Captain', 'Brigand leader',
         'Leader of the incompetent brigands; kidnaps and coordinates raids; engages in humorous rap battles with players.',
         'npcs/brigand_captain.png'),
        ('Helmford', 'Storyteller',
         'Grey‑haired storyteller and reader; catalyst victim and information source in the first quest.',
         'npcs/helmford.png'),
        ('Brantley', 'Innkeeper',
         'Innkeeper of the Hearth & Hart Inn; primary quest hook NPC who reluctantly reveals secrets to the party.',
         'npcs/brantley.png')
    ]
    if c.execute('SELECT COUNT(*) FROM npcs').fetchone()[0] == 0:
        c.executemany('INSERT INTO npcs (name, role, description, image) VALUES (?, ?, ?, ?);', sample_npcs)
        conn.commit()
    else:
        # update existing rows missing an image
        for name, role, description, image in sample_npcs:
            c.execute('UPDATE npcs SET image = ?, role = COALESCE(role, ?), description = COALESCE(description, ?) WHERE name = ? AND (image IS NULL OR image = "" );', (image, role, description, name))
        conn.commit()
    # Locations – insert if empty, otherwise update missing images
    sample_locations = [
        ('Brigand Camp Clearing', 'Camp',
         'A 30 ft × 30 ft clearing beside a creek, reached by muddy footprints and a cinnamon trail. A few tents are pitched haphazardly. Brigands bicker around a fire; one tries to sing a menacing song but forgets the lyrics halfway. Helmford is tied to a chair, complaining about splinters.',
         'locations/camp.png'),
        ('Cinnamon Butter Mill', 'Mill',
         'A mill dedicated to producing cinnamon butter—an export and obsession in the region. Its trade and supply chains destabilise towns and draw criminals and guild politics.',
         'locations/mill.png'),
        ('Emberbridge', 'Town',
         'A town to the south hosting a SPORTS festival. It becomes the next destination after events at Hearthfall, as rumours warn that the butter route is in danger and a courier warns that the butter route is in danger and the festival is threatened by a butter embargo plot tied to the Cinnamon Guild.',
         'locations/town.png'),
        ('Hearthfall', 'Town',
         'A small town where travellers gather at the Hearth & Hart Inn. Recently troubled by disappearances and rumours tied to an old mill. Locals whisper about strange nighttime footsteps and keep their distance from places with bad histories.',
         'locations/hearthfall.png'),
        ('Hot-Air Balloon Outpost', 'Outpost',
         'A hot‑air balloon port where every balloon captain seems suspiciously exhausted. A rare infrastructure oddity used for transport and rumour exchange.',
         'locations/balloon.png'),
        ('Llama Farm', 'Farm',
         'A farm where llamas are treated with unusual seriousness—almost like sacred war beasts. Llama farms appear with suspicious frequency across Petersgate.',
         'locations/llama_farm.png'),
        ('Muddy Road & Chase Route', 'Road',
         'A muddy chase route used in Act III. The party pursues brigands by wagon across potholes, mud puddles, and unexpected obstacles like wandering cows. Cinnamon scent intensifies along the route, acting as a strange trail marker.',
         'locations/road.png'),
        ('Petersgate', 'Region',
         'A grounded medieval region of small towns and quiet villages, deep forests, abandoned mills, and odd roadside attractions. The supernatural is whispered, old rivalries simmer under polite smiles, roads are long and muddy, every tavern keeps at least one secret. Cinnamon butter is revered, and llamas are mysteriously plentiful.',
         'locations/petersgate.png')
    ]
    if c.execute('SELECT COUNT(*) FROM locations').fetchone()[0] == 0:
        c.executemany('INSERT INTO locations (name, region, description, image) VALUES (?, ?, ?, ?);', sample_locations)
        conn.commit()
    else:
        for name, region, description, image in sample_locations:
            c.execute('UPDATE locations SET image = ?, region = COALESCE(region, ?), description = COALESCE(description, ?) WHERE name = ? AND (image IS NULL OR image = "");', (image, region, description, name))
        conn.commit()
    # Quests – insert if empty, otherwise update missing images and fields
    sample_quests = [
        ('Brigands at Hearthfall Inn', 'Not Started',
         'A group of incompetent brigands storm the inn, demand butter and kidnap Helmford. The party must stop them and uncover the secrets of the Cinnamon Guild.',
         'quests/brigands.png'),
        ('Festival at Emberbridge', 'Locked',
         'The butter festival in Emberbridge is threatened by a plot to monopolise cinnamon butter. Only by completing the inn quest and following the butter route will the party unlock this adventure.',
         'quests/festival.png')
    ]
    if c.execute('SELECT COUNT(*) FROM quests').fetchone()[0] == 0:
        c.executemany('INSERT INTO quests (name, status, summary, image) VALUES (?, ?, ?, ?);', sample_quests)
        conn.commit()
    else:
        for name, status, summary, image in sample_quests:
            # only update summary/image/status if missing or shorter to avoid overwriting user updates
            c.execute('UPDATE quests SET image = COALESCE(image, ?), status = COALESCE(status, ?), summary = COALESCE(summary, ?) WHERE name = ?;', (image, status, summary, name))
        conn.commit()
    # Playbooks
    # Define comprehensive playbooks for each quest.  These entries include DM
    # actions, read‑aloud text, skill checks, humour prompts and outcomes,
    # enabling a Dungeon Master to run the adventure entirely from the app.
    quest_playbooks = {
        'Brigands at Hearthfall Inn': [
            (
                'Act I – Arrival at Hearthfall',
                "Read to party:\n\n"
                "The Hearth & Hart Inn stands at the centre of Hearthfall, a weathered two‑storey structure with a red‑tiled roof darkened by years of rain. A faded wooden sign depicting a stag beside a hearth hangs above the door. Inside, a low fire crackles beneath thick beams blackened with smoke. A handful of locals sit in quiet conversation, their voices subdued, as the smell of bread and spiced butter hangs warmly in the air.\n\n"
                "DM actions:\n"
                "• Invite each player to describe how their character enters the inn and what they do immediately. Encourage quirks without forcing humour — Normulus scans exits, Llamasha yawns or mutters ‘SPORTS’, Jeremithreal drifts toward the kitchen, Rissio softly hums, Alexandria sniffs for cinnamon butter, Zach checks his mirror, Carlosimos looks for space to roll something heavy, Avacodoine sneezes near the door.\n"
                "• Introduce Brantley, the gruff but practical innkeeper. He warns that travellers and locals have disappeared and mutters about a cursed mill.\n"
                "• Introduce Helmford, a grey‑haired storyteller reading by the fire. He glances up at poetic lines and nods appreciatively.\n\n"
                "Rumour table (roll d4 or choose):\n"
                "1) Strange footsteps have been heard in the streets at night, but no one’s brave enough to follow them.\n"
                "2) Some say bandits, others say something older — the mill always comes up.\n"
                "3) The town councillor has shut himself away. Fear makes cowards of good men.\n"
                "4) The mill’s cursed. Always has been. That’s why it’s still standing.\n\n"
                "Skill checks:\n"
                "• Insight DC 10: Brantley is deeply worried about the inn’s future.\n"
                "• Persuasion DC 12: Brantley admits travellers from Emberbridge have also vanished.\n"
                "• Perception DC 11: Helmford’s satchel contains a partially visible map marked with the old mill.\n\n"
                "Humour prompts (use at most one):\n"
                "• If cinnamon butter is mentioned, Alexandria becomes visibly distracted and asks about stock.\n"
                "• If Rissio quotes a Hamilton‑style line, an NPC gasps and murmurs, ‘Ancient words…’.\n"
                "• If Jeremithreal mentions puzzle glue, Brantley stares, then nods respectfully."
            ),
            (
                'Act II – Brigand Chaos',
                "Read to party:\n\n"
                "The calm shatters as the inn’s doors burst open. Muddy figures tumble inside, slipping on the wet floor. One shouts, ‘Nobody move — butter inspection!’ Another waves a soggy parchment labelled ‘Cinnamon Tax Notice’ like a royal decree. Their leader points dramatically at the bard. ‘You! Sing!’\n\n"
                "Brigand description:\n"
                "Six brigands wearing mismatched armour, boots caked in mud and faintly smelling of cinnamon. They look more like desperate farmers than hardened criminals.\n\n"
                "Brigand shouting table (roll d6 during chaos):\n"
                "1) Show me your butter licence!\n"
                "2) Hands up if you’re holding cinnamon!\n"
                "3) This inn is under arrest!\n"
                "4) Why is the bard singing show tunes?\n"
                "5) We demand Hamilton!\n"
                "6) Nobody look at my hat! (He has no hat.)\n\n"
                "DM notes:\n"
                "• The brigands’ true goal is to grab Helmford and flee. They are not lethal and have poor morale.\n"
                "• Use persuasion DC 12 to stall them by arguing about butter laws. Performance DC 13 allows Rissio to challenge them musically. Creative use of items and skills (gluing doors, bowling, licking) can distract them.\n"
                "• Brigand stats: Captain AC 12 HP 12; Brigands AC 10 HP 8; damage 1d4+1 bludgeoning; morale: flee at half HP.\n\n"
                "Outcome:\n"
                "• A brigand eventually grapples Helmford and runs shouting, ‘To the mill!’ Dex DC 12 or Athletics DC 10 stops him. Whether stopped or not, proceed to the chase.\n\n"
                "Humour prompts (choose one):\n"
                "• Zachariah’s mirror rings mid‑battle; he answers as everyone pauses awkwardly.\n"
                "• Avacodoine sneezes when hay is waved, blinding a brigand briefly.\n"
                "• Llamasha shouts ‘SPORTS!’ and allies gain a morale boost."
            ),
            (
                'Act III – Wagon Pursuit',
                "Read to party:\n\n"
                "Brantley points outside. ‘Take the wagon!’ Before anyone can argue, Alexandria leaps aboard and grabs the reins.\n\n"
                "Chase structure:\n"
                "• Each round, players describe actions, roll appropriate skills and compare the group’s average to the DCs. Below 10: mishap, no progress. 10–14: maintain distance. 15–19: gain ground. 20+: overtake or block the brigands.\n"
                "• Skill guidance: Alexandria — Dex/Vehicles; Rissio — Performance; Jeremithreal — Intelligence (creative solutions); Carlosimos — Athletics; Avacodoine — Intimidation; Zachariah — Dex (disadvantage if on mirror).\n\n"
                "Chase events (roll d6):\n"
                "1) Mud splash — Dex save DC 10 or slip.\n"
                "2) Cow in road — Carlos may attempt Athletics DC 12 to clear.\n"
                "3) Loose wheel — Jeremithreal may glue it (Int DC 12).\n"
                "4) Mirror rings — Zachariah is distracted.\n"
                "5) Cinnamon scent — Alexandria gains advantage.\n"
                "6) Llamasha shouts ‘SPORTS!’ granting +1 to the next roll."
            ),
            (
                'Act IV – Brigand Camp',
                "Read to party:\n\n"
                "A clearing beside a creek. Tents slumped, butter barrels scattered. Brigands argue around a fire. Helmford sits tied to a chair, criticising their rhymes.\n\n"
                "Approach options:\n"
                "• Stealth, negotiation, intimidation, deception, musical duel (rap battle), or combat.\n\n"
                "Rap battle option (Rissio): Performance vs Captain (+1), DC 14. Advantage if quoting multiple Hamilton‑style lines. Success convinces them to release Helmford and ask for an autograph. Tie grants a surprise round. Failure lets the brigands gain +1 attack on the first round.\n\n"
                "Alternative resolutions:\n"
                "• Persuasion DC 12: Offer partial cinnamon to release Helmford.\n"
                "• Intimidation DC 13: Avacodoine’s licking threat sends them fleeing.\n"
                "• Deception DC 14: Carlosimos claims Butter Guild audit while Jeremithreal glues a badge.\n\n"
                "Combat notes:\n"
                "• Clearing 30×30 ft. Mud causes Dex DC 10 when charging. Brigands flee at half HP."
            ),
            (
                'Act V – Return & Celebration',
                "Read to party:\n\n"
                "Cheers greet your return. Bread, butter, laughter. Brantley declares you heroes. Helmford speaks of darker plans — an embargo, Emberbridge, and the SPORTS festival.\n\n"
                "Rewards:\n"
                "• Cinnamon butter rations, a tube of puzzle glue, avocado snack, bowling pin charm, wagon upgrade coupon, SPORTS pennant, free stay for Normulus.\n"
                "• Level up to 2.\n\n"
                "Hook for the next quest:\n"
                "A courier arrives breathless: ‘Emberbridge needs help. The butter route is in danger.’"
            )
        ],
        'Festival at Emberbridge': [
            (
                'Act I – The Road to Emberbridge',
                "Read to party:\n\n"
                "The road south stretches long and uneven, carved through low hills and open fields. Wagon ruts cut deep into the mud, and the wind carries the distant scent of grain, smoke and something sweet — cinnamon, faint but persistent. Emberbridge lies days away at the confluence of river and road, lifeline of half the region’s commerce.\n\n"
                "DM actions:\n"
                "• Emphasise travel weight: weather, campfires, watch shifts and the slow passage of time. Encourage quiet character moments.\n\n"
                "Travel encounters (choose or roll):\n"
                "• A broken wagon abandoned by the roadside, its butter barrels split and half‑stolen.\n"
                "• A merchant limping toward Hearthfall, furious and frightened, claiming ‘guild auditors’ seized his goods.\n"
                "• A llama farm where animals are penned unusually tight and the farmer is jumpy.\n"
                "• A rainstorm that forces the party to shelter early, testing supplies and patience.\n\n"
                "Skill checks:\n"
                "• Survival DC 11: Track unusually heavy wagon traffic.\n"
                "• Insight DC 12: Merchants speak of fear, not just theft.\n"
                "• Perception DC 10: Cinnamon residue appears deliberately marked, not spilled.\n\n"
                "Humour prompt (use one):\n"
                "• Alexandria insists on driving through worsening conditions; NPC travellers beg to walk instead.\n"
                "• Jeremithreal calmly discusses stew ratios while rain pours through camp.\n"
                "• Llamasha falls asleep mid‑watch and insists she was ‘resting her eyes for SPORTS’."
            ),
            (
                'Act II – Arrival at Emberbridge',
                "Read to party:\n\n"
                "Emberbridge rises ahead — stone buildings clustered around a broad wooden bridge spanning a fast‑moving river. Banners flap above warehouses and counting houses. The air smells of spice, wet wood and tension. Guards at the gate watch every wagon with open suspicion.\n\n"
                "DM actions:\n"
                "• Introduce the town as busy but strained: trade slowed, tempers short.\n\n"
                "Gate guard lines:\n"
                "• ‘No guild mark, no crossing.’\n"
                "• ‘Ask questions if you want. Just don’t block the road.’\n\n"
                "Key locations introduced:\n"
                "• The Bridge Market: stalls half‑empty, merchants arguing with inspectors.\n"
                "• The Counting House: guild records kept under heavy watch.\n"
                "• The Mill Road: warehouses along the river, several shuttered.\n\n"
                "Skill checks:\n"
                "• Persuasion DC 12: Learn shipments have been seized ‘legally’.\n"
                "• Investigation DC 13: Guild seals on notices are inconsistent.\n"
                "• Perception DC 11: Some guards avoid eye contact when asked about orders.\n\n"
                "Humour prompt (use one):\n"
                "• Rissio quotes a poetic line about bridges; a clerk writes it down reverently.\n"
                "• Carlosimos debates a guard about the structural integrity of the bridge using bowling metaphors.\n"
                "• Zachariah receives a mirror call mid‑argument, derailing a tense moment."
            ),
            (
                'Act III – The Cinnamon Guild',
                "Read to party:\n\n"
                "The Cinnamon Guildhall stands apart from the other trade houses — cleaner, quieter, guarded by men who watch without speaking. A polished emblem hangs above the door: crossed sheaves and a spiral of spice.\n\n"
                "DM actions:\n"
                "• The guild operates through paperwork, intimidation and legal pressure, not open villainy.\n\n"
                "Key NPC – Guild Factor Marwen:\n"
                "• Vibe: Polite, cold and controlled.\n"
                "• Motivation: Maintain order and profit by any means.\n"
                "• Quirk: Never raises her voice; taps her fingers when displeased.\n\n"
                "Marwen example lines:\n"
                "• ‘We regulate chaos.’\n"
                "• ‘Scarcity teaches obedience.’\n"
                "• ‘Butter moves empires more quietly than swords.’\n\n"
                "Interaction options:\n"
                "• Persuasion DC 13: Marwen admits shortages are intentional ‘for stability’.\n"
                "• Deception DC 14: Claim Hearthfall exemption papers exist.\n"
                "• Intimidation DC 13: Avacodoine’s silent stare unnerves junior clerks.\n\n"
                "Hidden truths:\n"
                "• The guild is staging embargoes to control regional festivals and markets.\n"
                "• SPORTS festivals increase demand — and leverage.\n\n"
                "Humour prompt (use one):\n"
                "• Jeremithreal suggests gluing ledgers together ‘for clarity’ and clerks take notes.\n"
                "• Llamasha whispers ‘SPORTS’ reverently inside the hall."
            ),
            (
                'Act IV – Sabotaged Route',
                "Read to party:\n\n"
                "Downriver, the road narrows. Burned wagons lie tipped in the mud, their wheels split clean. This wasn’t banditry — it was methodical sabotage.\n\n"
                "DM actions:\n"
                "• Emphasise danger and stakes: guild enforcers and environmental hazards await.\n\n"
                "Encounters:\n"
                "• Ambush by hired enforcers posing as auditors.\n"
                "• Social confrontation with a merchant coerced into compliance.\n"
                "• Environmental hazard: collapsing riverbank requiring swift action.\n\n"
                "Enforcer notes:\n"
                "• Better trained than brigands; fight to disable, not kill. Withdraw if overwhelmed.\n\n"
                "Skill checks:\n"
                "• Athletics DC 12: Stabilise a collapsing wagon.\n"
                "• Intimidation DC 13: Break an enforcer’s resolve.\n"
                "• Performance DC 12: Rissio rallies frightened merchants.\n\n"
                "Humour prompt (use one):\n"
                "• Carlosimos bowls an enforcer into the riverbank.\n"
                "• Alexandria drives through debris without slowing.\n"
                "• Zachariah finishes a call mid‑fight and apologises."
            ),
            (
                'Act V – Choices & Consequences',
                "Read to party:\n\n"
                "By nightfall, the truth is clear. Emberbridge’s trade is being strangled quietly, legally and deliberately.\n\n"
                "DM actions:\n"
                "• Present a choice rather than a victory lap. Make consequences clear.\n\n"
                "Player options:\n"
                "• Expose the guild publicly, risking retaliation.\n"
                "• Secretly aid merchants, becoming enemies of the guild.\n"
                "• Negotiate limited release to protect the SPORTS festival only.\n\n"
                "Outcomes:\n"
                "• Public exposure: Trade resumes briefly; enemies made.\n"
                "• Secret aid: Gratitude earned; danger follows quietly.\n"
                "• Negotiation: Festival saved; injustice continues elsewhere.\n\n"
                "Rewards:\n"
                "• Trade favours, upgraded wagon parts, rare spices and political contacts.\n\n"
                "Hook for future quests:\n"
                "• Whispers of guild influence beyond Emberbridge.\n"
                "• Rumours of mills operating at night.\n"
                "• SPORTS festival preparations underway under heavy guard."
            )
        ]
    }

    # Insert or update playbook entries for each quest.  If an act already
    # exists, its content is updated.  Otherwise a new entry is created.
    for quest_name, acts in quest_playbooks.items():
        q_row = c.execute('SELECT id FROM quests WHERE name = ?;', (quest_name,)).fetchone()
        if q_row:
            qid = q_row[0]
            for act_title, act_content in acts:
                existing = c.execute('SELECT id FROM playbooks WHERE quest_id = ? AND act_title = ?;', (qid, act_title)).fetchone()
                if existing:
                    c.execute('UPDATE playbooks SET content = ? WHERE id = ?;', (act_content, existing[0]))
                else:
                    c.execute('INSERT INTO playbooks (quest_id, act_title, content) VALUES (?, ?, ?);', (qid, act_title, act_content))
            conn.commit()
    # Players – insert if empty, otherwise update missing images
    sample_players = [
        ('Alexandria', 'Rogue / Scout; party wagon driver',
         'Quiet, observant and comedic understatement. Reckless wagon driver obsessed with cinnamon butter and take‑out food.',
         'players/alexandria.png'),
        ('Avacodoine', 'Ranger / Trickster; silent duelist',
         'Quiet, mischievous, fierce and unpredictable. Loves avocados more than life. Allergic to grass and pineapple and throws avocados as weapons.',
         'players/avacodoine.png'),
        ('Carlosimos', 'Barbarian / Fighter Hybrid',
         'Huge heart, very funny, argumentative; loves debating anything. Wields a magical bowling ball and speaks in bowling metaphors.',
         'players/carlosimos.png'),
        ('Jeremithreal', 'Wizard / Artificer Hybrid; scholar‑chef',
         'Quiet intellect with gentle humour. Constantly reading; master of culinary arts (especially breakfast). Uses exquisite cheese and delicate spices in spells.',
         'players/jeremithreal.png'),
        ('Llamasha', 'Barbarian or Paladin‑style warrior',
         'Fearless, loving, sometimes chaotic. Soft spot for llamas and Normulus. Mild narcolepsy; shouts “SPORTS!” as a war cry.',
         'players/llamasha.png'),
        ('Normulus', 'Tank / Fighter',
         'Strong, slightly awkward and fiercely loyal. Strategically brilliant but socially confused. Fiercely protective of the party.',
         'players/normulus.png'),
        ('Rissio', 'Bard',
         'Quiet, emotionally expressive and theatrical. Speaks in elegant metaphors and dramatic whispers. Heart of the party and the storyteller.',
         'players/rissio.png'),
        ('Zachariah', 'Monk / Brawler',
         'High‑energy, hyperactive and hyper‑competitive. Loves showing off and eating absurd quantities without gaining weight. Constantly hungry.',
         'players/zachariah.png')
    ]
    if c.execute('SELECT COUNT(*) FROM players').fetchone()[0] == 0:
        c.executemany('INSERT INTO players (name, role, description, image) VALUES (?, ?, ?, ?);', sample_players)
        conn.commit()
    else:
        for name, role, description, image in sample_players:
            c.execute('UPDATE players SET image = ?, role = COALESCE(role, ?), description = COALESCE(description, ?) WHERE name = ? AND (image IS NULL OR image = "");', (image, role, description, name))
        conn.commit()
    # Items – insert if empty, otherwise update missing images
    sample_items = [
        ('Cinnamon Butter', 'Consumable',
         'A sweet, spiced spread prized in Petersgate. Restores a small amount of HP when eaten and gives advantage on one Charisma check with locals.',
         '5 gp', 'items/cinnamon_butter.png'),
        ('Butter Knife of Sharpness', 'Weapon',
         'A humble butter knife imbued with arcane sharpness. Deals 1d4+1 damage and is considered magical for overcoming resistances.',
         '15 gp', 'items/butter_knife.png'),
        ('Puzzle Glue (Hume Glue)', 'Tool',
         'A jar of powerful adhesive that can mend broken items or hold surfaces together. Useful in puzzles and repairing equipment.',
         '10 gp', 'items/hume_glue.png')
    ]
    if c.execute('SELECT COUNT(*) FROM items').fetchone()[0] == 0:
        c.executemany('INSERT INTO items (name, type, description, value, image) VALUES (?, ?, ?, ?, ?);', sample_items)
        conn.commit()
    else:
        for name, type_, description, value, image in sample_items:
            c.execute('UPDATE items SET image = ?, type = COALESCE(type, ?), description = COALESCE(description, ?), value = COALESCE(value, ?) WHERE name = ? AND (image IS NULL OR image = "");', (image, type_, description, value, name))
        conn.commit()
    # Spells – insert if empty, otherwise update missing images
    sample_spells = [
        ('Cinnamon Blast', '1st‑level evocation',
         'You conjure a swirling blast of cinnamon powder. Each creature in a 15‑ft cone must make a Dexterity save or take 2d6 fire damage and be coated in fragrant spice.',
         'spells/cinnamon_blast.png'),
        ('Butter Shield', '1st‑level abjuration',
         'A shimmering shield of butter manifests around you, granting +2 AC until the start of your next turn. The shield emits a warm, sweet aroma.',
         'spells/butter_shield.png'),
        ('Warm Hearth', 'Cantrip',
         'Create a small, magical hearth that crackles with heat. Provides warmth and bright light in a 10‑ft radius for 1 hour. Can be used to cook or stave off frostbite.',
         'spells/warm_hearth.png')
    ]
    if c.execute('SELECT COUNT(*) FROM spells').fetchone()[0] == 0:
        c.executemany('INSERT INTO spells (name, level, description, image) VALUES (?, ?, ?, ?);', sample_spells)
        conn.commit()
    else:
        for name, level, description, image in sample_spells:
            c.execute('UPDATE spells SET image = ?, level = COALESCE(level, ?), description = COALESCE(description, ?) WHERE name = ? AND (image IS NULL OR image = "");', (image, level, description, name))
        conn.commit()
    conn.close()


### Flask app configuration
app = Flask(__name__)

# Detailed character sheets for each player.  These summaries capture the
# essence of the printed cards provided by the user, including role,
# appearance, personality quirks, motivations, secrets, relationships and
# guidance for play.  When adding a new player to the campaign, you can
# extend this dictionary with additional entries.
PLAYER_SHEETS = {
    'Normulus': {
        'role': 'Front‑line defender and tactical mind; the quiet, awkward guardian whose seriousness can be mistaken for intimidation.',
        'appearance': 'Broad shoulders, square jaw and a perpetual near‑frown. He wears practical iron‑and‑leather armour kept immaculately maintained. Hands clasped behind his back like a watchman, eyes scanning every room for exits or threats.',
        'quirks': 'Literal and analytical. Accidentally flexes when annoyed, breaking chairs or tankards. Misinterprets metaphors and mutters combat plans under his breath even during casual conversation.',
        'motivations': 'Wants to protect the party (especially Llamasha) and to understand social nuance. Fears failing those he cares for and being emotionally vulnerable. Secretly hates cinnamon butter but pretends to enjoy it for morale.',
        'secrets': 'Keeps a folded parchment of tactical “failure scenarios” updated nightly. Has practised confessing his feelings to Llamasha dozens of times.',
        'relationships': 'Llamasha: deep affection; they share the pet name “Normlasha”. Jeremithreal: admires his intellect despite the glue fixation. Rissio: finds her presence calming, though Hamilton quotes go over his head.',
        'gm_notes': 'Low, steady voice; over‑serious and calculating. Sample lines: “This situation demands a structured retreat.” “I do not glower; my face simply rests this way.” “Llamasha, please stop shouting ‘SPORTS’ near unstable structures.”',
        'stats': {
            'Strength': 4,
            'Defense': 5,
            'Awareness': 4,
            'Resolve': 3,
            'Social Grace': 2,
            'Special': 'Guardian’s Vigil – protects allies instinctively'
        },
        'tagline': 'The Shield Who Thinks Too Much.'
    },
    'Llamasha': {
        'role': 'Ferocious frontline striker fuelled by enthusiasm, love and mysterious bursts of narcolepsy.',
        'appearance': 'Strong build with a braid adorned with ribbons, bells and seasonal decorations. Armour is etched with crude drawings of llamas and her smile is bright enough to terrify bandits.',
        'quirks': 'Joyous, loud and affectionate. Randomly shouts “SPORTS!” mid‑combat and falls asleep standing up. Treats llamas like sacred beasts and winter holidays like holy days.',
        'motivations': 'Wants to protect her friends, celebrate everything and impress Normulus. Fears missing out on festivities or letting down “Normlasha”. Keeps a hidden stash of ornaments for emergency decorating.',
        'secrets': 'Pretends her narcolepsy doesn’t bother her but worries it might someday endanger the party.',
        'relationships': 'Normulus: soul‑bond‑level affection and constant teasing. Allie (Alexandria): loves her reckless wagon driving, calling it “SPORTS ON WHEELS”. Rissio: sways dramatically whenever Rissio sings.',
        'gm_notes': 'Bright, bold and impulsive with emotional swings like summer storms. Sample lines: “SPORTS!!! … Sorry, it just comes out.” “Do you SEE that llama? A perfect creature!” “Normulus, stop calculating and FEEL the snow!”',
        'stats': {
            'Strength': 5,
            'Fury': 5,
            'Holiday Spirit': 5,
            'Stamina': 4,
            'Focus': 3,
            'Special': '“SPORTS!” – random burst of power'
        },
        'tagline': 'The Warrior of Joy, Fury, and Occasionally Sleep.'
    },
    'Jeremithreal': {
        'role': 'Utility mage‑artificer, inventive problem‑solver, wagon chef and wielder of enchanted kitchen knives.',
        'appearance': 'Travelling scholar robes with pockets overflowing with notes. A bandolier of gleaming culinary knives and tiny jars of prototype glue clink softly. Eyes always scanning sentences in a book.',
        'quirks': 'Soft‑spoken and thoughtful. Narrates combat like a recipe (“Fold gently into the skull… excellent”). Offers puzzle glue as a solution to every problem and reads while walking, requiring redirection away from cliffs.',
        'motivations': 'Aims to master subtle magic, perfect his omelette technique and understand old texts. Fears wasting ingredients, losing his glue or improperly whisked emotions.',
        'secrets': 'His glue is stronger than he admits and he worries about what it might accidentally bind. Knows a forgotten culinary enchantment he hasn’t told the party about.',
        'relationships': 'Rissio: deep intellectual admiration. Allie: provides her with portable breakfasts. Carlosimos: secretly sharpens his bowling ball while he sleeps.',
        'gm_notes': 'Gentle, pacing and scholarly; mutters formulae under his breath. Sample lines: “A pinch of force, a dash of trajectory… serve.” “Puzzle glue can fix emotional wounds. In theory.” “Breakfast solves 72% of conflicts.”',
        'stats': {
            'Intelligence': 5,
            'Crafting': 5,
            'Magic': 4,
            'Dexterity': 3,
            'Social Warmth': 3,
            'Special': 'Puzzle Glue Mastery'
        },
        'tagline': 'The Scholar of Knives, Glue, and Breakfast.'
    },
    'Rissio': {
        'role': 'Emotional centre, musical spellcaster and powerful hero in narrative influence.',
        'appearance': 'Graceful posture with a cloak that moves like whispered poetry. Soft, expressive eyes reflecting candlelight. Instrument always tuned as if awaiting a moment of destiny.',
        'quirks': 'Gentle, dramatic and poetic; speaks in metaphors and half‑sung phrases. Quotes Hamilton lines that NPCs perceive as ancient wisdom. Objects sometimes vibrate or harmonise during her songs. Hums when nervous.',
        'motivations': 'Wants to inspire hope and find truth beneath the world’s quiet magic. Fears losing her voice or failing at emotionally pivotal moments.',
        'secrets': 'Her songs occasionally reveal glimpses of things she does not yet understand. Carries a hidden page of unfinished lyrics she can’t bring herself to complete.',
        'relationships': 'Normulus & Llamasha: mediates their conflicts between seriousness and chaos. Jeremithreal: harmonises with his recipe incantations. Carlosimos: believes his bowling cadence has musical potential.',
        'gm_notes': 'Soft, melodic and warm; every line a breath of theatre. Sample lines: “Look around… isn’t this moment worth remembering?” “Courage sings louder than fear.” “History has its eyes on us.”',
        'stats': {
            'Music Magic': 5,
            'Presence': 5,
            'Empathy': 4,
            'Lore': 3,
            'Subtle Drama': 4,
            'Special': 'Hamiltonian Bardic Echo'
        },
        'tagline': 'The Bard of Quiet Fire and Hamiltonian Legend.'
    },
    'Alexandria': {
        'role': 'Scout, rogue and driver of impossible momentum; cinnamon‑butter enthusiast.',
        'appearance': 'Hood pulled low over sharp, observant eyes. Hands stained with wagon grease. Clothes optimised for movement and cinnamon smuggling. Always has crumbs somewhere.',
        'quirks': 'Dryly humorous and calm under pressure. Says “What?” every ten minutes, even when she heard perfectly. Detects cinnamon butter like a bloodhound. Drives wagons like storms wearing wheels.',
        'motivations': 'Craves faster wagons, perfect cinnamon butter and zero responsibility. Fears grass (on Ava’s behalf), losing the wagon and disappointing Rissio.',
        'secrets': 'Keeps notes on every road, ditch, hazard and bakery across Petersgate. Has illegally modified several wagons without telling their owners.',
        'relationships': 'Avacodoine: protects her from grassy terrain. Carlosimos: shares a mutual love of chaotic ideas. Jeremithreal: respects his breakfast discipline.',
        'gm_notes': 'Muted and deadpan with impeccable timing. Sample lines: “… What?” “I’ll drive.” (Everyone winces.) “Is that cinnamon? Hand it over.”',
        'stats': {
            'Dexterity': 5,
            'Driving': 6,
            'Stealth': 3,
            'Perception': 4,
            'Willpower': 3,
            'Special': 'Perfect Wagon Handling'
        },
        'tagline': 'The Quiet Rogue with the Terrifying Wagon.'
    },
    'Zachariah': {
        'role': 'High‑energy striker, chaotic distraction, perpetual eater and mirror communicator.',
        'appearance': 'Lean, athletic frame with bright, enthusiastic eyes. Clothes are slightly singed from exertion. Belt packed with snacks and a magical mirror always on his hip.',
        'quirks': 'Friendly, impulsive and competitive. Eats constantly without gaining weight. Girlfriend calls via magical mirror at exactly the worst possible moment. Boasts about training routines to anyone who didn’t ask.',
        'motivations': 'Wants to impress his girlfriend, win every challenge and never stop moving. Fears his metabolism slowing or missing a mirror call.',
        'secrets': 'Practises declarations of love in front of the mirror. Once lost a fight because he paused mid‑punch to take a call.',
        'relationships': 'Carlosimos: partner in chaos. Alexandria: admires her reckless mastery of wagons. Rissio: deeply moved by her songs but embarrassed to admit it.',
        'gm_notes': 'Fast and energetic, easily interrupted by mirror chimes. Sample lines: “Hold on—hey babe! Yeah I’m in a fight. No, you’re more important.” “I could definitely punch that. Or eat it.” “Competition accepted. What’s the competition?”',
        'stats': {
            'Agility': 5,
            'Strength': 4,
            'Metabolism': 6,
            'Focus': 3,
            'Charm': 3,
            'Special': 'Girlfriend’s Mirror Call'
        },
        'tagline': 'The Monk Powered by Metabolism and Love.'
    },
    'Carlosimos': {
        'role': 'Bruiser, comedian and philosopher of improbable debates; wielder of a magical bowling ball.',
        'appearance': 'Massive frame with a booming voice and a beard like storm clouds. An enormous enchanted bowling ball strapped to his back. Clothes smell faintly of alley wax and triumph.',
        'quirks': 'Warm‑hearted, argumentative and theatrical. Speaks in bowling metaphors during combat. Debates everything — even things that aren’t debates. Rolls his ball absentmindedly through rooms.',
        'motivations': 'Seeks glory through strikes, good arguments and protecting friends loudly. Fears gutterballs in front of witnesses and running out of things to argue about.',
        'secrets': 'Practises dramatic monologues addressed to his bowling ball. Has bowled in sacred halls where one should not bowl.',
        'relationships': 'Zachariah: fellow chaos engine. Alexandria: terrified admiration for her thumb‑breaking ability. Rissio: believes her songs improve his aim.',
        'gm_notes': 'Loud, rolling cadence; always sounds ready to yell “STRIKE!”. Sample lines: “TIME TO STRIKE!” “You’re about to get split!” “Debate me, coward!”',
        'stats': {
            'Strength': 5,
            'Emotion': 5,
            'Debate Skill': 4,
            'Accuracy': 3,
            'Subtlety': 2,
            'Special': 'Bowling Ball of Striking'
        },
        'tagline': 'The Barbarian of Bowling and Big Emotions.'
    },
    'Avacodoine': {
        'role': 'Stealth striker, unpredictable wild card and avocado devotee.',
        'appearance': 'Hooded, slim and fast. A belt full of small throwing items (knives, stones, spoons) and eyes narrow and calculating. She keeps an avocado like a holy relic.',
        'quirks': 'Quiet, intense and mischievous. Allergic to grass — sneezes violently. Allergic to pineapple — sneezes even more violently. Licks faces in combat, horrifying them deeply.',
        'motivations': 'Desires avocados, efficient fights and no grass. Fears grass touching her skin, losing her throwing weapons and misplacing the sacred avocado.',
        'secrets': 'Has broken more thumbs than she can count. Once infiltrated a forbidden orchard seeking avocado knowledge.',
        'relationships': 'Alexandria: relies on her to avoid grassy roads. Carlosimos: enjoys his chaos from a distance. Normulus: respects his seriousness; he respects her unpredictability.',
        'gm_notes': 'Speaks few words; communicates through pointed stares and thunderous sneezes. Sample lines: “Grass.” (sneeze) “… I throw it.” “Avocado.”',
        'stats': {
            'Dexterity': 5,
            'Stealth': 5,
            'Throwing': 5,
            'Temper': 3,
            'Allergy Resilience': 2,
            'Special': 'Avocado Precision'
        },
        'tagline': 'Silent Blade, Breaker of Thumbs, Enemy of Grass.'
    }
}
# Initialize the database on import
init_db()


@app.teardown_appcontext
def close_connection(exception):
    """Close the database connection at the end of the request."""
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


### Utility functions

def get_counts():
    """Return counts for each major entity used on the dashboard."""
    db = get_db()
    counts = {}
    for table in ['npcs', 'locations', 'quests', 'sessions', 'players', 'items', 'spells']:
        counts[table] = db.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
    return counts


### Routes

@app.route('/')
def dashboard():
    """Render the campaign dashboard showing summary statistics and recent entries."""
    counts = get_counts()
    recent_npcs = query_db('SELECT * FROM npcs ORDER BY id DESC LIMIT 3')
    recent_locations = query_db('SELECT * FROM locations ORDER BY id DESC LIMIT 3')
    recent_quests = query_db('SELECT * FROM quests ORDER BY id DESC LIMIT 3')
    return render_template(
        'dashboard.html',
        counts=counts,
        recent_npcs=recent_npcs,
        recent_locations=recent_locations,
        recent_quests=recent_quests,
        title="The Heroes of Petersgate – A Family D&D Adventure",
        subtitle="An evolving dark fantasy story through the marshlands of Petersgate."
    )


@app.route('/npcs')
def npcs():
    """List all NPCs."""
    npcs = query_db('SELECT MIN(id) as id, name, role, description, image FROM npcs GROUP BY name ORDER BY name ASC')
    return render_template('npcs.html', npcs=npcs)


@app.route('/npc/<int:npc_id>')
def npc_detail(npc_id):
    """Show detailed information about a single NPC."""
    npc = query_db('SELECT * FROM npcs WHERE id = ?', (npc_id,), one=True)
    if npc is None:
        return redirect(url_for('npcs'))
    return render_template('npc_detail.html', npc=npc)


@app.route('/npc/new', methods=['GET', 'POST'])
def npc_new():
    """Create a new NPC via a form."""
    if request.method == 'POST':
        name = request.form['name'].strip()
        role = request.form['role'].strip()
        description = request.form['description'].strip()
        image = request.form['image'].strip() or None
        execute_db('INSERT INTO npcs (name, role, description, image) VALUES (?, ?, ?, ?)', (name, role, description, image))
        return redirect(url_for('npcs'))
    return render_template('npc_form.html', title='Create NPC')


@app.route('/locations')
def locations():
    """List all locations."""
    locations = query_db('SELECT MIN(id) as id, name, region, description, image FROM locations GROUP BY name ORDER BY name ASC')
    return render_template('locations.html', locations=locations)


@app.route('/location/<int:location_id>')
def location_detail(location_id):
    location = query_db('SELECT * FROM locations WHERE id = ?', (location_id,), one=True)
    if location is None:
        return redirect(url_for('locations'))
    return render_template('location_detail.html', location=location)


@app.route('/location/new', methods=['GET', 'POST'])
def location_new():
    if request.method == 'POST':
        name = request.form['name'].strip()
        region = request.form['region'].strip()
        description = request.form['description'].strip()
        image = request.form['image'].strip() or None
        execute_db('INSERT INTO locations (name, region, description, image) VALUES (?, ?, ?, ?)', (name, region, description, image))
        return redirect(url_for('locations'))
    return render_template('location_form.html', title='Create Location')


@app.route('/quests')
def quests():
    quests = query_db('SELECT * FROM quests ORDER BY id ASC')
    return render_template('quests.html', quests=quests)


@app.route('/quest/<int:quest_id>', methods=['GET', 'POST'])
def quest_detail(quest_id):
    quest = query_db('SELECT * FROM quests WHERE id = ?', (quest_id,), one=True)
    if quest is None:
        return redirect(url_for('quests'))
    acts = query_db('SELECT * FROM playbooks WHERE quest_id = ? ORDER BY id ASC', (quest_id,))
    if request.method == 'POST':
        status = request.form.get('status', '').strip()
        summary = request.form.get('summary', '').strip()
        execute_db('UPDATE quests SET status = ?, summary = ? WHERE id = ?', (status, summary, quest_id))
        return redirect(url_for('quest_detail', quest_id=quest_id))
    return render_template('quest_detail.html', quest=quest, acts=acts)


@app.route('/quest/new', methods=['GET', 'POST'])
def quest_new():
    if request.method == 'POST':
        name = request.form['name'].strip()
        status = request.form['status'].strip()
        summary = request.form['summary'].strip()
        image = request.form['image'].strip() or None
        execute_db('INSERT INTO quests (name, status, summary, image) VALUES (?, ?, ?, ?)', (name, status, summary, image))
        return redirect(url_for('quests'))
    return render_template('quest_form.html', title='Create Quest')


@app.route('/playbook/<int:quest_id>')
def playbook_detail(quest_id):
    quest = query_db('SELECT * FROM quests WHERE id = ?', (quest_id,), one=True)
    acts = query_db('SELECT * FROM playbooks WHERE quest_id = ? ORDER BY id ASC', (quest_id,))
    return render_template('playbook_detail.html', quest=quest, acts=acts)


@app.route('/items')
def items():
    items = query_db('SELECT * FROM items ORDER BY id ASC')
    return render_template('items.html', items=items)


@app.route('/item/<int:item_id>')
def item_detail(item_id):
    item = query_db('SELECT * FROM items WHERE id = ?', (item_id,), one=True)
    if item is None:
        return redirect(url_for('items'))
    return render_template('item_detail.html', item=item)


@app.route('/item/new', methods=['GET', 'POST'])
def item_new():
    if request.method == 'POST':
        name = request.form['name'].strip()
        type_ = request.form['type'].strip()
        description = request.form['description'].strip()
        value = request.form['value'].strip()
        image = request.form['image'].strip() or None
        execute_db('INSERT INTO items (name, type, description, value, image) VALUES (?, ?, ?, ?, ?)', (name, type_, description, value, image))
        return redirect(url_for('items'))
    return render_template('item_form.html', title='Create Item')


@app.route('/spells')
def spells_list():
    spells = query_db('SELECT * FROM spells ORDER BY id ASC')
    return render_template('spells.html', spells=spells)


@app.route('/spell/<int:spell_id>')
def spell_detail(spell_id):
    spell = query_db('SELECT * FROM spells WHERE id = ?', (spell_id,), one=True)
    if spell is None:
        return redirect(url_for('spells_list'))
    return render_template('spell_detail.html', spell=spell)


@app.route('/spell/new', methods=['GET', 'POST'])
def spell_new():
    if request.method == 'POST':
        name = request.form['name'].strip()
        level = request.form['level'].strip()
        description = request.form['description'].strip()
        image = request.form['image'].strip() or None
        execute_db('INSERT INTO spells (name, level, description, image) VALUES (?, ?, ?, ?)', (name, level, description, image))
        return redirect(url_for('spells_list'))
    return render_template('spell_form.html', title='Create Spell')


@app.route('/players')
def players_list():
    players = query_db('SELECT * FROM players ORDER BY id ASC')
    return render_template('players.html', players=players)


@app.route('/player/<int:player_id>')
def player_detail(player_id):
    player = query_db('SELECT * FROM players WHERE id = ?', (player_id,), one=True)
    if player is None:
        return redirect(url_for('players_list'))
    # Look up extended sheet information for the player.  If no sheet is
    # defined (e.g. for newly created characters) the template will fall
    # back to displaying the basic description.
    sheet = PLAYER_SHEETS.get(player['name'])
    return render_template('player_detail.html', player=player, sheet=sheet)


@app.route('/player/new', methods=['GET', 'POST'])
def player_new():
    if request.method == 'POST':
        name = request.form['name'].strip()
        role = request.form['role'].strip()
        description = request.form['description'].strip()
        image = request.form['image'].strip() or None
        execute_db('INSERT INTO players (name, role, description, image) VALUES (?, ?, ?, ?)', (name, role, description, image))
        return redirect(url_for('players_list'))
    return render_template('player_form.html', title='Create Player')


@app.route('/sessions')
def sessions_list():
    sessions = query_db('SELECT * FROM sessions ORDER BY id DESC')
    return render_template('sessions.html', sessions=sessions)


@app.route('/session/<int:session_id>')
def session_detail(session_id):
    session = query_db('SELECT * FROM sessions WHERE id = ?', (session_id,), one=True)
    if session is None:
        return redirect(url_for('sessions_list'))
    return render_template('session_detail.html', session=session)


@app.route('/session/new', methods=['GET', 'POST'])
def session_new():
    if request.method == 'POST':
        title = request.form['title'].strip()
        session_date = request.form['session_date'].strip()
        summary = request.form['summary'].strip()
        execute_db('INSERT INTO sessions (title, session_date, summary) VALUES (?, ?, ?)', (title, session_date, summary))
        return redirect(url_for('sessions_list'))
    return render_template('session_form.html', title='Create Session')


@app.route('/dm_guide')
def dm_guide():
    quests = query_db('SELECT * FROM quests ORDER BY id ASC')
    return render_template('dm_guide.html', quests=quests)


if __name__ == '__main__':
    app.run(debug=True)