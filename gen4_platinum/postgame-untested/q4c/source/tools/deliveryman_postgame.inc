
UncPostgame_TryShowDeliveryman:
    GoToIfUnset FLAG_GAME_COMPLETED, MysteryGiftDeliveryman_HideDeliveryman
    Call UncPostgame_FindEventGift
    GoToIfEq VAR_0x8007, 0, MysteryGiftDeliveryman_HideDeliveryman
    ClearFlag FLAG_HIDE_MART_MYSTERY_GIFT_DELIVERYMAN
    UnloadMysteryGiftNotReceived
    End

UncPostgame_FindEventGift:
    SetVar VAR_0x8007, 1
    CheckItem ITEM_MEMBER_CARD, 1, VAR_0x8006
    GoToIfEq VAR_0x8006, FALSE, UncPostgame_FindEventGiftEnd
    SetVar VAR_DISTRIBUTION_EVENT_DARKRAI, 0x1209
    SetVar VAR_0x8007, 2
    CheckItem ITEM_OAKS_LETTER, 1, VAR_0x8006
    GoToIfEq VAR_0x8006, FALSE, UncPostgame_FindEventGiftEnd
    SetVar VAR_DISTRIBUTION_EVENT_SHAYMIN, 0x1112
    CallIfEq VAR_SHAYMIN_EVENT_STATE, 0, UncPostgame_SetShayminEventState
    SetVar VAR_0x8007, 3
    CheckItem ITEM_SECRET_KEY, 1, VAR_0x8006
    GoToIfEq VAR_0x8006, FALSE, UncPostgame_FindEventGiftEnd
    SetVar VAR_DISTRIBUTION_EVENT_ROTOM, 0x1103
    SetVar VAR_0x8007, 4
    CheckItem ITEM_AZURE_FLUTE, 1, VAR_0x8006
    GoToIfEq VAR_0x8006, FALSE, UncPostgame_FindEventGiftEnd
    SetVar VAR_DISTRIBUTION_EVENT_ARCEUS, 0x1123
    SetVar VAR_0x8007, 5
    GoToIfUnset FLAG_UNUSED_0x006D, UncPostgame_FindEventGiftEnd
    SetVar VAR_0x8007, 0
UncPostgame_FindEventGiftEnd:
    Return

UncPostgame_SetShayminEventState:
    SetVar VAR_SHAYMIN_EVENT_STATE, 1
    Return

UncPostgame_TryGiveEventGift:
    GoToIfUnset FLAG_GAME_COMPLETED, MysteryGiftDeliveryman_NoMoreGifts
    Call UncPostgame_FindEventGift
    GoToIfEq VAR_0x8007, 0, MysteryGiftDeliveryman_NoMoreGifts
    GetTimeOfDay VAR_RESULT
    SetVar VAR_0x8008, VAR_RESULT
    BufferPlayerName 0
    GoToIfEq VAR_0x8008, TIMEOFDAY_MORNING, UncPostgame_MorningGreeting
    GoToIfEq VAR_0x8008, TIMEOFDAY_DAY, UncPostgame_MiddayGreeting
    Message MysteryGiftDeliveryman_Text_EveningGreeting
    GoTo UncPostgame_GiveEventGift

UncPostgame_MorningGreeting:
    Message MysteryGiftDeliveryman_Text_MorningGreeting
    GoTo UncPostgame_GiveEventGift

UncPostgame_MiddayGreeting:
    Message MysteryGiftDeliveryman_Text_MiddayGreeting
    GoTo UncPostgame_GiveEventGift

UncPostgame_GiveEventGift:
    GoToIfEq VAR_0x8007, 5, UncPostgame_GiveManaphyEgg
    CallIfEq VAR_0x8007, 1, UncPostgame_PickMemberCard
    CallIfEq VAR_0x8007, 2, UncPostgame_PickOaksLetter
    CallIfEq VAR_0x8007, 3, UncPostgame_PickSecretKey
    CallIfEq VAR_0x8007, 4, UncPostgame_PickAzureFlute
    CanFitItem VAR_0x8004, 1, VAR_RESULT
    GoToIfEq VAR_RESULT, FALSE, UncPostgame_CannotGiveItem
    PlayFanfare SEQ_FANFA4_sseq
    BufferPlayerName 0
    CallIfEq VAR_0x8007, 1, UncPostgame_MsgMemberCard
    CallIfEq VAR_0x8007, 2, UncPostgame_MsgOaksLetter
    CallIfEq VAR_0x8007, 3, UncPostgame_MsgSecretKey
    CallIfEq VAR_0x8007, 4, UncPostgame_MsgAzureFlute
    WaitFanfare
    Message MysteryGiftDeliveryman_Text_LookForwardNextVisit
    WaitButton
    AddItem VAR_0x8004, 1, VAR_RESULT
    Call UncPostgame_FindEventGift
    GoTo MysteryGiftDeliveryman_UnloadGiftNotReceived

UncPostgame_PickMemberCard:
    SetVar VAR_0x8004, ITEM_MEMBER_CARD
    Return

UncPostgame_PickOaksLetter:
    SetVar VAR_0x8004, ITEM_OAKS_LETTER
    Return

UncPostgame_PickSecretKey:
    SetVar VAR_0x8004, ITEM_SECRET_KEY
    Return

UncPostgame_PickAzureFlute:
    SetVar VAR_0x8004, ITEM_AZURE_FLUTE
    Return

UncPostgame_MsgMemberCard:
    Message MysteryGiftDeliveryman_Text_ReceivedMemberCard
    Return

UncPostgame_MsgOaksLetter:
    Message MysteryGiftDeliveryman_Text_ReceivedOaksLetter
    Return

UncPostgame_MsgSecretKey:
    Message MysteryGiftDeliveryman_Text_ReceivedSecretKey
    Return

UncPostgame_MsgAzureFlute:
    Message MysteryGiftDeliveryman_Text_ReceivedAzureFlute
    Return

UncPostgame_CannotGiveItem:
    BufferItemName 0, VAR_0x8004
    Message MysteryGiftDeliveryman_Text_CannotGiveItem_HaveTooMany
    WaitButton
    GoTo MysteryGiftDeliveryman_UnloadGiftNotReceived

UncPostgame_GiveManaphyEgg:
    GetPartyCount VAR_RESULT
    GoToIfGe VAR_RESULT, MAX_PARTY_SIZE, UncPostgame_CannotGivePokemon
    PlayFanfare SEQ_FANFA4_sseq
    BufferPlayerName 0
    Message MysteryGiftDeliveryman_Text_ReceivedManaphyEgg
    WaitFanfare
    Message MysteryGiftDeliveryman_Text_LookForwardNextVisit
    WaitButton
    GiveEgg SPECIES_MANAPHY, 1001
    SetFlag FLAG_UNUSED_0x006D
    GoTo MysteryGiftDeliveryman_UnloadGiftNotReceived

UncPostgame_CannotGivePokemon:
    Message MysteryGiftDeliveryman_Text_CannotGivePokemon_PartyFull
    WaitButton
    GoTo MysteryGiftDeliveryman_UnloadGiftNotReceived
