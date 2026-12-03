using System;
using System.Collections.Generic;

namespace PKHeX.Core;

/// PKHaX: Space World '97 item names (pret pokegold-spaceworld item_constants.asm / data/items/names.asm) and what the demo engine does with them.
public static class SW97Items
{
    public const int Berry = 0x8D;
    public const int Apple = 0x8E;
    public const int TMHolder = 0x9D;
    public const int Mail = 0x9E;
    public const int LastJumpTableItem = 0xAA;

    public static readonly string[] ItemNames =
    [
        "(none)", "Master Ball", "Ultra Ball", "Item 03", "Great Ball", "Poke Ball",
        "Town Map", "Bicycle", "Moon Stone", "Antidote", "Burn Heal", "Ice Heal",
        "Awakening", "Parlyz Heal", "Full Restore", "Max Potion", "Hyper Potion", "Super Potion",
        "Potion", "Escape Rope", "Repel", "Max Elixer", "Fire Stone", "Thunderstone",
        "Water Stone", "Item 19", "Hp Up", "Protein", "Iron", "Carbos",
        "Item 1E", "Calcium", "Rare Candy", "X Accuracy", "Leaf Stone", "Item 23",
        "Nugget", "Poke Doll", "Full Heal", "Revive", "Max Revive", "Guard Spec",
        "Super Repel", "Max Repel", "Dire Hit", "Item 2D", "Fresh Water", "Soda Pop",
        "Lemonade", "X Attack", "Item 32", "X Defend", "X Speed", "X Special",
        "Coin Case", "Itemfinder", "Poke Flute", "Exp Share", "Old Rod", "Good Rod",
        "Item 3C", "Super Rod", "Pp Up", "Ether", "Max Ether", "Elixer",
        "Mystic Petal", "White Feather", "Confuse Claw", "Wisdom Orb", "Steel Shell", "Up Grade",
        "Strange Thread", "Big Leaf", "Quick Needle", "Item 4B", "Sharp Stone", "Black Feather",
        "Sharp Fang", "Snakeskin", "Electric Pouch", "Toxic Needle", "Kings Rock", "Strange Power",
        "Life Tag", "Poison Fang", "Cordyceps", "Dragon Fang", "Silverpowder", "Digging Claw",
        "Item 5A", "Amulet Coin", "Migraine Seed", "Counter Cuff", "Talisman Tag", "Strange Water",
        "Twistedspoon", "Attack Needle", "Power Bracer", "Hard Stone", "Item 64", "Jiggling Balloon",
        "Fire Mane", "Slowpoketail", "Earth", "Stick", "Flee Feather", "Ice Fang",
        "Fossil Shard", "Gross Garbage", "Big Pearl", "Champion Belt", "Tag", "Spell Tag",
        "5 Yen Coin", "Guard Thread", "Stimulus Orb", "Calm Berry", "Thick Club", "Focus Orb",
        "Item 78", "Detect Orb", "Long Tongue", "Lotto Ticket", "Everstone", "Sharp Horn",
        "Lucky Egg", "Long Vine", "Moms Love", "Smokescreen", "Wet Horn", "Skateboard",
        "Crimson Jewel", "Invisible Wall", "Sharp Scythe", "Item 87", "Ice Bikini", "Thunder Fang",
        "Fire Claw", "Twin Horns", "Spike", "Berry", "Apple", "Metal Coat",
        "Pretty Tail", "Water Tail", "Leftovers", "Ice Wing", "Thunder Wing", "Fire Wing",
        "Item 96", "Dragon Scale", "Berserk Gene", "Heart Stone", "Fire Tail", "Thunder Tail",
        "Sacred Ash", "Tm Holder", "Mail", "Ball Holder", "Bag", "Important Bag",
        "Poison Stone", "Item A3", "Item A4", "Item A5", "Item A6", "Item A7",
        "Item A8", "Item A9", "Item AA", "Item AB", "Item AC", "Item AD",
        "Item AE", "Item AF", "Item B0", "Item B1", "Item B2", "Item B3",
        "Item B4", "Item B5", "Item B6", "Item B7", "Item B8", "Item B9",
        "Item BA", "Item BB", "Item BC", "Item BD", "Item BE", "Item BF",
        "Item C0", "Item C1", "Item C2", "Item C3", "Item C4", "Item C5",
        "Item C6", "Item C7", "Item C8", "Item C9", "Item CA", "Item CB",
        "Item CC", "Item CD", "Item CE", "Item CF", "Item D0", "Item D1",
        "Item D2", "Item D3", "Item D4", "Item D5", "Item D6", "Item D7",
        "Item D8", "Item D9", "Item DA", "Item DB", "Item DC", "Item DD",
        "Item DE", "Item DF", "Item E0", "Item E1", "Item E2", "Item E3",
        "Item E4", "Item E5", "Item E6", "Item E7", "Item E8", "Item E9",
        "Item EA", "Item EB", "Item EC", "Item ED", "Item EE", "Item EF",
        "Item F0", "Item F1", "Item F2", "Item F3", "Item F4", "Item F5",
        "Item F6", "Item F7", "Item F8", "Item F9", "Item FA", "Item FB",
        "Item FC", "Item FD", "Item FE", "Item FF",
    ];
    public static readonly string[] ItemNamesJapanese =
    [
        "", "マスターボール", "ハイパーボール", "しようきんし", "スーパーボール", "モンスターボール", "タウンマップ", "じてんしゃ",
        "つきのいし", "どくけし", "やけどなおし", "こおりなおし", "ねむけざまし", "まひなおし", "かいふくのくすり", "まんたんのくすり",
        "すごいキズぐすり", "いいキズぐすり", "キズぐすり", "あなぬけのヒモ", "むしよけスプレー", "ピーピーマックス", "ほのおのいし", "かみなりのいし",
        "みずのいし", "しようきんし", "マックスアップ", "タウリン", "ブロムヘキシン", "インドメタシン", "しようきんし", "リゾチウム",
        "ふしぎなアメ", "ヨクアタール", "リーフのいし", "しようきんし", "きんのたま", "ピッピにんぎょう", "なんでもなおし", "げんきのかけら",
        "げんきのかたまり", "エフェクトガード", "シルバースプレー", "ゴールドスプレー", "クリィテカッター", "しようきんし", "おいしいみず", "サイコソーダ",
        "ミックスオレ", "プラスパワー", "しようきんし", "ディフェンダー", "スピーダー", "スペシャルアップ", "コインケース", "ダウジングマシン",
        "ポケモンのふえ", "がくしゅうそうち", "ボロのつりざお", "いいつりざお", "しようきんし", "すごいつりざお", "ポイントアップ", "ピーピーエイド",
        "ピーピーリカバー", "ピーピーエイダー", "しんぴのはなびら", "しろいハネ", "どさくさのツメ", "ちしきのたま", "はがねのこうら", "アップグレード",
        "ふしぎないと", "おっきなはっぱ", "せんせいのハリ", "しようきんし", "とがったいし", "くろいハネ", "とがったまえば", "ヘビのぬけがら",
        "でんきぶくろ", "もうどくバリ", "おうじゃのしるし", "ふしぎなちから", "いのちのおふだ", "どくのキバ", "とうちゅうかそう", "りゅうのキバ",
        "ぎんのこな", "あなほりのツメ", "しようきんし", "おまもりこばん", "ずつうのタネ", "はんげきのうでわ", "まよけのおふだ", "ふしぎなみず",
        "まがったスプーン", "こうげきバリ", "パワーリスト", "かたいいし", "しようきんし", "ぷよぷよふうせん", "ほのおのたてがみ", "おいしいシッポ",
        "アース", "ながねぎ", "にげあしのハネ", "こおりのキバ", "かせきのかけら", "きたないゴミ", "おっきなしんじゅ", "おうじゃのベルト",
        "おふだ", "のろいのおふだ", "５えんだま", "まもりのいと", "しげきだま", "おちつきのみ", "ふといホネ", "きあいだま",
        "しようきんし", "みきりだま", "ながいした", "ふくびきけん", "かわらずのいし", "とがったツノ", "しあわせタマゴ", "ながいツタ",
        "ははのあい", "えんまく", "しめったツノ", "スケボー", "まっかなほうせき", "みえないカべ", "するどいカマ", "しようきんし",
        "こおりのビキニ", "いかずちのキバ", "ほのおのツメ", "２ほんのツノ", "ごすんくぎ", "きのみ", "リンゴ", "メタルコート",
        "きれいなシッポ", "みずのシッポ", "たべのこし", "こおりのつばさ", "かみなりのつばさ", "ほのおのつばさ", "しようきんし", "りゅうのウロコ",
        "はかいのいでんし", "こころのいし", "ほのおのシッポ", "かみなりのシッポ", "せいなるはい", "わざマシンホルダ", "メール", "ボールホルダ",
        "どうぐ", "だいじなどうぐ", "どくのいし", "みしよう", "みしよう", "みしよう", "みしよう", "みしよう",
        "みしよう", "みしよう", "しようきんし", "みしよう", "みしよう", "みしよう", "みしよう", "みしよう",
        "みしよう", "みしよう", "みしよう", "みしよう", "しようきんし", "みしよう", "みしよう", "みしよう",
        "みしよう", "みしよう", "みしよう", "みしよう", "みしよう", "みしよう", "しようきんし", "みしよう",
        "みしよう", "みしよう", "みしよう", "みしよう", "わざマシン{02d:x}", "しようきんし", "わざマシン{02d:x}", "しようきんし",
        "わざマシン{02d:x}", "ひでんマシン{02d:x}", "しようきんし", "", "", "", "", "",
        "", "", "", "", "", "", "", "",
        "", "", "", "", "", "", "", "",
        "", "", "", "", "", "", "", "",
        "", "", "", "", "", "", "", "",
        "", "", "", "", "", "", "", "",
        "", "", "", "", "", "", "", "",
    ];

    public static string GetName(int item, bool english = true)
    {
        if ((uint)item > 0xFF)
            return "Item " + item.ToString("X2");
        if (item >= 0xC4)
            return TMName(item);
        var name = english ? ItemNames[item] : ItemNamesJapanese[item];
        return name.Length == 0 ? ItemNames[item] : name;
    }

    private static string TMName(int item) => item switch
    {
        <= 0xC7 => "TM" + (item - 0xC4 + 1).ToString("00"),
        0xC8 => "Item C8 (TM gap)",
        <= 0xE0 => "TM" + (item - 0xC9 + 5).ToString("00"),
        0xE1 => "Item E1 (TM gap)",
        <= 0xF7 => "TM" + (item - 0xE2 + 29).ToString("00"),
        <= 0xFE => "HM" + (item - 0xF8 + 1).ToString("00"),
        _ => "Item FF",
    };

    private static readonly HashSet<int> KeyItems = [0x06, 0x07, 0x36, 0x37, 0x38, 0x39, 0x3A, 0x3B, 0x3D, 0x7B, 0x83, 0xA0]; // PKHaX

    public static IReadOnlyCollection<int> KeyItemList => KeyItems; // PKHaX

    public static bool IsKeyItem(int item) => KeyItems.Contains(item);

    private static readonly HashSet<int> Working =
    [
        0x01, 0x02, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F, 0x10, 0x11, 0x12, 0x13, 0x14, 0x15,
        0x16, 0x17, 0x18, 0x1A, 0x1B, 0x1C, 0x1D, 0x1F, 0x20, 0x21, 0x22, 0x25, 0x26, 0x27, 0x28, 0x29, 0x2A, 0x2B, 0x2C,
        0x2E, 0x2F, 0x30, 0x31, 0x33, 0x34, 0x35, 0x36, 0x38, 0x3E, 0x3F, 0x40, 0x41, TMHolder,
    ];

    public static bool HasWorkingEffect(int item) => Working.Contains(item);

    public static bool HasNoJumpEntry(int item) => item is >= 0xAB and <= 0xC3;

    public static bool IsNativeHeld(int item) => item is 0 or Berry or Apple;

    public static bool IsHeldEffectRead(int item) => SW97Tables.HeldEffectRead.Contains(item); // PKHaX: the battle engine checks this item's HELD_ effect

    public static string DescribeHeld(int item) => item == 0 || IsHeldEffectRead(item) ? string.Empty : "Held, it does nothing: the demo engine never reads its held effect."; // PKHaX

    public static IReadOnlyList<int> BagChoices()
    {
        var list = new List<int>();
        for (int i = 1; i <= 0xFF; i++)
        {
            if (HasWorkingEffect(i))
                list.Add(i);
        }
        return list;
    }

    public static string Describe(int item)
    {
        if (item == 0)
            return string.Empty;
        if (HasNoJumpEntry(item))
            return "No entry in the item jump table: using it would jump into whatever follows the table.";
        if (!HasWorkingEffect(item) && item <= LastJumpTableItem)
            return "Its use effect is a stub in the demo (\"isn't the time\").";
        return string.Empty;
    }
}
