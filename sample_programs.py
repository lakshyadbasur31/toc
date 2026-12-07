"""
Sample GML programs illustrating various compiler features and diagnostics.
"""

SAMPLE_PROGRAMS = {
    "1. Dungeon Escape (Standard)": """GAME DungeonEscape {

    GRID 10 10;

    PLAYER START 0 0;

    ITEM KEY AT 3 2;

    DOOR AT 8 8;

    RULE CollectKey {
        WHEN PLAYER AT KEY;
        THEN SET HAS_KEY TRUE;
    }

    RULE UnlockDoor {
        WHEN PLAYER AT DOOR AND HAS_KEY;
        THEN WIN GAME;
    }
}
""",

    "2. Multi-Item Adventure (Potion & Relic)": """GAME CrystalCave {

    GRID 8 8;

    PLAYER START 1 1;

    ITEM POTION AT 2 4;
    ITEM RELIC AT 6 2;

    DOOR AT 7 7;

    RULE DrinkPotion {
        WHEN PLAYER AT POTION;
        THEN SET HAS_POTION TRUE;
    }

    RULE FindRelic {
        WHEN PLAYER AT RELIC AND HAS_POTION;
        THEN SET HAS_RELIC TRUE;
    }

    RULE EscapeCave {
        WHEN PLAYER AT DOOR AND HAS_RELIC;
        THEN WIN GAME;
    }
}
""",

    "3. Redundant & Dead Rules (Optimizer Test)": """GAME OptimizerDemo {

    GRID 6 6;

    PLAYER START 0 0;

    ITEM GEM AT 2 2;

    DOOR AT 5 5;

    RULE CollectGem {
        WHEN PLAYER AT GEM AND PLAYER AT GEM;
        THEN SET HAS_GEM TRUE;
    }

    // Contradictory condition: HAS_GEM and NOT HAS_GEM simultaneously
    RULE ImpossibleRule {
        WHEN HAS_GEM AND NOT HAS_GEM;
        THEN SET IMPOSSIBLE TRUE;
    }

    // Duplicate rule with identical logic
    RULE CollectGemCopy {
        WHEN PLAYER AT GEM;
        THEN SET HAS_GEM TRUE;
    }

    RULE Escape {
        WHEN PLAYER AT DOOR AND HAS_GEM;
        THEN WIN GAME;
    }
}
""",

    "4. Error: Syntax Error": """GAME BrokenSyntax {

    GRID 10 10

    PLAYER START 0 0;
    
    // Missing semicolon and malformed rule
    RULE Test {
        WHEN PLAYER AT
        THEN WIN GAME;
    }
}
""",

    "5. Error: Out of Bounds Coordinates": """GAME OutOfBoundsGame {

    GRID 5 5;

    PLAYER START 0 0;

    // Item and door are beyond grid boundaries (0..4)
    ITEM SWORD AT 12 15;

    DOOR AT 9 9;

    RULE Win {
        WHEN PLAYER AT DOOR;
        THEN WIN GAME;
    }
}
""",

    "6. Error: Undefined Identifiers & Clashes": """GAME UndefinedVars {

    GRID 6 6;

    PLAYER START 0 0;

    ITEM COIN AT 2 2;

    DOOR AT 4 4;

    RULE BadCondition {
        // GHOST_KEY was never declared as an ITEM
        WHEN PLAYER AT GHOST_KEY;
        THEN SET HAS_KEY TRUE;
    }

    RULE BadState {
        // UNKNOWN_FLAG was never SET anywhere
        WHEN PLAYER AT DOOR AND UNKNOWN_FLAG;
        THEN WIN GAME;
    }
}
"""
}
