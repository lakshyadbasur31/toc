GAME DungeonEscape {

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
