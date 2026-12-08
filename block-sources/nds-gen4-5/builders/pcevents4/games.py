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
DP = dict(src='pce4dp.c', smg=0x021C59D4, random=0x0201B9EC, freeint=0x0202AD94,
          hook_get=0x0202AF9C, hook_free=0x0202B020, smg_lit=(0x20,),
          sig=dict(hook_get='b5a3acfe22e47e4429bb2f08e3046ef2316b78b5', hook_free='4db2b77419e2f9db83cb4b74397d2d5eb5593ca1',
                   freeint='5810ae1b6ea064b2a17756719c3379aa7d79ed0e', random='809dcea66d963564664a855df310267e8d38bc0e'))
GAMES = {
    'ADAE': dict(DP, name='Diamond', tsv='events-diamond-pearl.tsv', sha1='a46233d8b79a69ea87aa295a0efad5237d02841e'),
    'APAE': dict(DP, name='Pearl', tsv='events-diamond-pearl.tsv', sha1='99083bf15ec7c6b81b4ba241ee10abd9e80999ac'),
    'CPUE': dict(PT, name='Platinum', tsv='events-platinum.tsv', sha1='ce81046eda7d232513069519cb2085349896dec7'),
    'IPKE': dict(HGSS, name='HeartGold', tsv='events-heartgold-soulsilver.tsv', sha1='4fcded0e2713dc03929845de631d0932ea2b5a37'),
    'IPGE': dict(HGSS, name='SoulSilver', tsv='events-heartgold-soulsilver.tsv', sha1='f8dc38ea20c17541a43b58c5e6d18c1732c7e582'),
}
