PT = dict(smg=0x021C07A0, random=0x0201D2E8, checksum=0x02025C84, freeint=0x0202DC48, save_entry=31,
          hook_get=0x0202DF18, hook_free=0x0202DF78, type_max=14)
HGSS = dict(smg=0x021D2AF4, random=0x0201FD44, checksum=0x0202893C, freeint=0x0202DD7C, save_entry=27,
            hook_get=0x0202E068, hook_free=0x0202E0C8, type_max=16)
GAMES = {
    'CPUE': dict(PT, name='Platinum', tsv='events-platinum.tsv', sha1='ce81046eda7d232513069519cb2085349896dec7'),
    'IPKE': dict(HGSS, name='HeartGold', tsv='events-heartgold-soulsilver.tsv', sha1='4fcded0e2713dc03929845de631d0932ea2b5a37'),
    'IPGE': dict(HGSS, name='SoulSilver', tsv='events-heartgold-soulsilver.tsv', sha1='f8dc38ea20c17541a43b58c5e6d18c1732c7e582'),
}
