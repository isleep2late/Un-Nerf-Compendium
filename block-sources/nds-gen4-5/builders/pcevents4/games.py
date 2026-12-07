PT = dict(smg=0x021C07A0, random=0x0201D2E8, checksum=0x02025C84, freeint=0x0202DC48, save_entry=31,
          hook_get=0x0202DF18, hook_free=0x0202DF78, type_max=14, smg_lit=(0x24,),
          sig=dict(hook_get='6ad05ff230aa43c7b1c90380cca96e9bbc2ba696', hook_free='dd84ab16fad12a19a03bcb51c4607422290debe6',
                   freeint='4d7b870f3b926d898072400c71d44712a514c3b6', random='5bf1a2a909c87e219f9a37f8d03e4ee4f5be2b15',
                   checksum='9e978b9e613bfe0cd4ad0c426b86de22961a021f'))
HGSS = dict(smg=0x021D2AF4, random=0x0201FD44, checksum=0x0202893C, freeint=0x0202DD7C, save_entry=27,
            hook_get=0x0202E068, hook_free=0x0202E0C8, type_max=16, smg_lit=(0x24,),
            sig=dict(hook_get='6ad05ff230aa43c7b1c90380cca96e9bbc2ba696', hook_free='5f1584d967b68c8711e746d131d21d9e906bedac',
                     freeint='2f4e4b06c5796c56cabf95dbe0afb57fb9e534a8', random='5bf1a2a909c87e219f9a37f8d03e4ee4f5be2b15',
                     checksum='56396ab54f3526d18f83df27d489997d4d307acd'))
GAMES = {
    'CPUE': dict(PT, name='Platinum', tsv='events-platinum.tsv', sha1='ce81046eda7d232513069519cb2085349896dec7'),
    'IPKE': dict(HGSS, name='HeartGold', tsv='events-heartgold-soulsilver.tsv', sha1='4fcded0e2713dc03929845de631d0932ea2b5a37'),
    'IPGE': dict(HGSS, name='SoulSilver', tsv='events-heartgold-soulsilver.tsv', sha1='f8dc38ea20c17541a43b58c5e6d18c1732c7e582'),
}
