"""チェーンの読み・略称・よくある書きまちがい。探すときだけに使い、画面には出さない。

かなとカナ、全角と半角、記号のちがいはアプリの側でそろえるので、ここには書かない。
"""
NAMES = {
    "sawayaka": "爽やか sawayaka", "saizeriya": "サイゼリア サイゼ", "gusto": "gusto", "cocos": "cocos ココズ", "bikkuri": "びくドン びっくりドンキ", "sushiro": "すし郎 寿司郎",
    "hamazushi": "はまずし 浜寿司 はま寿し 浜すし", "kurasushi": "くらずし 倉寿司 蔵寿司 くら寿し むてんくらずし 無添くら寿司", "mcdonalds": "マック マクド mcdonald mac まくどなるど", "mos": "mos モスバーガ",
    "kfc": "けんたっきーふらいどちきん ケンチキ フライドチキン", "sukiya": "すきや すき屋 スキ家", "yoshinoya": "よしのや 吉野屋 吉牛 よしぎゅう 芳野家", "matsuya": "まつや 松家", "nakau": "なかう なか宇 中卯 なか卵",
    "marugame": "まるがめ 丸亀 まるがめせいめん 丸亀正麺 丸亀製面 丸亀うどん まるがめうどん 丸亀制麺 うどんの丸亀製麺", "cocoichi": "ココイチ ここいちばんや ココ壱 coco壱 ここ壱 カレーハウスcoco壱番屋 いちばんや", "gomihattin": "ごみはっちん ごみはっち 五味八",
    "bamiyan": "バーミアン", "jonathan": "ジョナ jonathan", "yumean": "ゆめあん", "steakgusto": "ステガス", "musashino": "むさしのもりこーひー 武蔵野森珈琲 むさしの森コーヒー むさ森", "aiya": "あいや", "tonkara": "とんからてい",
    "chawan": "ちゃわん 茶碗", "laohana": "らおはな", "syabuyo": "しゃぶよう しゃぶ陽", "totoya": "ととやみち うおやみち", "dennys": "dennys デニス", "royalhost": "ロイホ ロイヤル", "joyfull": "joyfull ジョイフルレストラン",
    "sato": "わしょくさと 和食レストランさと", "bigboy": "bigboy", "jollypasta": "ジョリパ ジョリーパ", "yohei": "はなやよへい よへい 花屋与兵衛 華屋与平", "bronco": "ブロンコ", "sagami": "わしょくめんどころさがみ 相模 さがみ", "yayoiken": "やよいけん 弥生軒",
    "kappasushi": "かっぱずし かっぱすし 河童寿司 カッパ寿司", "gyukaku": "ぎゅうかく", "ichiban": "じゅくせいやきにくいちばん 焼肉いちばん 焼肉一番 やきにくいちばん", "amiyaki": "あみやきてい 網焼亭 網焼き亭", "ringerhut": "リンガー ながさきちゃんぽん 長崎ちゃんぽん ringer",
    "hanamaru": "花丸うどん 花まるうどん", "sukesan": "すけさんうどん すけさん 助さんうどん", "kyubeiya": "きゅうべいや きゅうべえや 久兵衛", "katsuan": "かつあん", "katsuya": "勝屋 カツヤ", "matsunoya": "まつのや 松乃家 松乃屋 松の屋 松のや",
    "tenya": "てんどんてんや 天屋 天や", "kourakuen": "こうらくえん 幸楽園 後楽園", "freshness": "フレッシュネス", "zetteria": "ロッテリア", "misdo": "ミスド mister donut", "komeda": "こめだこーひー コメダコーヒー 米田珈琲", "dondon": "おべんとうどんどん どんどん",
    "tenjinya": "てんじんや てんじん 天神や", "kshoen": "やきにくはんてんきょうしょうえん きょうしょうえん", "nikukome": "かんどうのにくとこめ 肉と米", "sumire": "やきとりやすみれ 焼き鳥すみれ", "toriki": "とりきぞく トリキ とりき 鳥キ", "hakkenden": "はっけんでん 八犬伝",
    "uotami": "うおたみ", "shirokiya": "しろきや", "warawara": "わらわら", "ginji": "めききのぎんじ ぎんじ 銀二 銀次", "yamauchi": "やまうちのうじょう やまうち", "sennen": "せんねんのうたげ", "fukufuku": "ふくふくや 福々屋", "asakuma": "ステーキあさくま 朝熊",
    "ikinari": "いきステ いきなりすてーき", "anrakutei": "あんらくてい", "onyasai": "おんやさい しゃぶしゃぶおんやさい", "akakara": "あかから 赤辛", "tokubei": "にぎりのとくべい とくべえ とくべい", "shiroku": "しろくじちゅう", "br31": "31アイスクリーム 31アイス サーティーワン サーティワンアイス バスキンロビンス",
    "hottomotto": "ほか弁 ほかべん ほっかほっか ホットモット", "karayama": "唐山", "karayoshi": "からよし から好 唐好", "starbucks": "スタバ スタバックス starbucks", "tullys": "tullys タリーズコーヒ", "doutor": "ドトール doutor", "excelsior": "エクセ エクセルシオールカフェ", "doutorkitchen": "どとーるきっちん",
    "stmarc": "チョコクロ st.marc サンマルクカフェ", "ueshima": "うえしまこーひー 上島コーヒー", "coffeekan": "こーひーかん コーヒー館", "konas": "コナズコーヒー konas", "pronto": "pronto", "afternoontea": "アフタヌーンティールーム afternoontea アフタヌーンティー", "subway": "subway サブウエイ", "vdf": "ヴィドフランス ビドフランス viedefrance",
    "bagel": "ベーグルアンドベーグル べーぐる", "karin": "かじゅうこうぼうかりん かりん 果林", "gongcha": "gongcha 貢茶", "gindaco": "つきじぎんだこ 銀ダコ 銀蛸 ぎんだこ", "takohai": "たこやき たことはいぼーる", "beardpapa": "ビアード beard papa", "dipper": "ディッパー", "bricco": "カインズカフェ カインズ",
    "dominos": "ドミノピザ ドミノ dominos", "kamakura": "かまくらぱすた", "goemon": "ようめんやごえもん ごえもん 五右ェ門 五エ門", "vansan": "バンサン ヴァンサン イタリアンキッチン", "pietro": "pietro", "olive": "オリーブの岡 おりーぶのおか", "pomu": "ポムの木 ぽむのき", "vorno": "ボーノイタリア ボーノ ヴォーノ buono",
    "pepper": "ペッパー pepperlunch", "gkshokudo": "ぎゅうかくやきにくしょくどう 牛角食堂", "gogocurry": "ゴーゴー 55カレー gogocurry", "sutadon": "でんせつのすたどんや スタ丼 すたどん", "yamaokaya": "やまおかや 山岡屋", "denmaru": "でんまる", "kagetsu": "ラーメン花月 ラーメン花月嵐 かげつ 花月 かげつあらし",
    "tadokoro": "たどころしょうてん めんばたどころしょうてん 味噌屋 田所", "sugakiya": "寿がきや すがきや 寿がき屋", "rairaitei": "らいらいてい 来々亭 らいてい", "ichiran": "いちらん", "ippudo": "はかたいっぷうどう いっぷうどう 一風道", "ramenexpress": "ラーメンエクスプレス いっぷうどう", "ajisen": "あじせんらーめん あじせん",
    "yokozuna": "よこづな よこずな ラーメンよこづな", "makotoya": "まことや 誠屋 真屋", "kairikiya": "かいりきや きょうときたしらかわらーめんかいりきや かいりき 怪力屋", "machida": "まちだしょうてん いえけい", "yurakuya": "ゆうらくや ゆらくや うらくや", "bannai": "ばんない きたかたらーめんばんない 坂内食堂 板内", "shoan": "しょうあん かねあん",
    "yudetaro": "ゆでたろう ゆで太朗 もつじろう 茹で太郎", "yudetaro1": "ゆでたろう ゆで太朗 茹で太郎", "ogiso": "おぎそせいふんじょ おぎそ 小木曾 木曽製粉所", "sojibo": "そじぼう そじぼー", "mingei": "あじのみんげい", "hannosuke": "かねこはんのすけ てんどんかねこはんのすけ はんのすけ", "dohtonbori": "どうとんぼり 道頓堀 どうとん堀",
    "okonomihonpo": "おこのみやきほんぽ お好み焼き本舗", "osakaohsho": "おおさかおうしょう おうしょう 大阪王生", "longhu": "ロンフー longhu 龍虎", "hamayu": "はまゆう", "kisoji": "きそじ 木曾路 木曽地", "ginsara": "ぎんのさら 銀の皿 ぎんさら", "uogashi": "うおがしずし うおがし 魚河岸 沼津魚河岸 流れ鮨 流れ寿司 ながれずし ぬまづうおがしずし 魚がし寿司",
    "kushikatsu": "くしかつたなか 串田中 串揚げ田中 くしかつ", "gabuchiki": "ガブリチキン ガブチキ がぶりちきん", "nihonichi": "にほんいち にっぽんいち やきとりにほんいち からあげにほんいち", "torina": "とりぷろ とりな", "burgerking": "バーキン burgerking", "wendys": "ウェンディーズ ファーストキッチン ファッキン wendys ウエンディーズ",
    "domdom": "ドムドムバーガー domdom ドムドム", "sakura": "とんかつかぐらざかさくら かぐらざかさくら とんかつさくら", "ajisakura": "かぐらざかさくら あじふらいさくら アジフライ", "karubitaisho": "かるびたいしょう", "ishigamaya": "石がまやハンバーグ 石窯屋 石釜屋 石がま屋", "shijan": "かんこくりょうりしじゃん sijan", "kanoya": "えちごかのや かのや",
    "kineya": "きねや じかせいめんきねや 杵家", "oraga": "おらがそば おらが", "chanpon": "おうみちゃんぽんてい おうみちゃんぽん 近江ちゃんぽん", "tenkaippin": "てんかいっぴん 天一 てんいち 天下一品ラーメン", "ichikakuya": "いちかくや いっかくや 一角家 壱角屋 いえけい", "heartbread": "ハートブレッド アンティーク", "tengu": "てんぐ わしょくれすとらんてんぐ",
    "kamadoya": "ほんけかまどや かまどや 竈屋", "nanas": "ナナズ nanasgreentea", "shirokuc": "しろくじちゅう", "shirokud": "しろくじちゅう", "tempra": "てんぷらわしょくどころしろくじちゅう しろくじちゅう", "king": "やきにくきんぐ 焼き肉きんぐ 焼肉王 やきにくキング", "yuzuan": "ゆずあん 柚子庵 柚庵 ゆず案", "marugen": "まるげん まるげんらーめん 丸玄 丸原",
    "yakikaru": "やきたてのかるび 焼き立てのかるび やきかる", "stamina": "すたみなたろう スタミナ太朗", "ohsho": "ぎょうざのおうしょう おうしょう 餃子王将 京都王将", "kandon": "かんどん 感丼 カンドン", "ootoya": "おおとや 大戸家 おおとやごはんどころ", "pisola": "ぴそら", "gratefuls": "グレートフルズ グレイトフルズ gratefuls", "sunosuke": "すしのすけ ぬまづすしのすけ 寿司之助",
    "pizzala": "ピザラ pizzala ピザーラお届け", "pizzahut": "pizzahut ピザハッと", "ishimatsu": "いしまつ いしまつぎょうざ", "torisho": "とりしょう からあげとりしょう とりわらい", "yakitateya": "やきたてや", "megakebab": "メガケバブ", "nogami": "のがみ のがみはなれ 乃がみ 高級食パン", "uoman": "うおまん よこはまうおまん 魚萬 魚万",
    "bungo": "ぶんごたかだどりさかば ぶんごたかだどり", "bariyasu": "しろきやばりやすさかば ばりやす", "kabaya": "かばや きゅうしゅうりょうりかばや", "tensei": "てんせい てんぷらてんせい", "shoronpo": "たいわんしょうろんぽう しょうろんぽう ショウロンポウ", "doria": "こうべもとまちどりあ もとまちどりあ", "doriasweets": "チーズアンドドリア チーズ&ドリアスイーツ",
    "tsubakian": "まちやいたりあんぎおんつばきあん つばきあん 祇園椿庵 ぎおんつばきあん", "kurashiki": "くらしきこーひー くらしき 倉敷珈琲 倉敷珈琲店 倉式コーヒー", "chikuya": "ちくや けんこうそうざい 知久や 筑屋", "chateraise": "シャトレーズ", "waratako": "わらたこ 笑タコ", "hamataro": "はまたろう はままつぎょうざ 浜太朗", "hamataroeki": "はまたろう 浜太朗",
    "osakanadai": "あたみおさかなだいしょくどう おさかなだいしょくどう", "osakanagin": "あたみぎんざおさかなしょくどう おさかなしょくどう", "osakanahan": "あたみぎんざおさかなしょくどうはなれ おさかなしょくどうはなれ", "osakanadon": "おさかなどんぶりや おさかなどんや あたみえきまえおさかなどんぶりや", "osakanabis": "おさかなどんぶりやびすとろ なぎさちょう", "osakanagpo": "あたみおさかなしょくどう ごてんば",
    "atamipurin": "あたみぷりん", "atamiyogurt": "あたみよーぐると", "lapoppo": "ラポッポ らぽっぽ", "cozy": "ぎんざこーじーこーなー コージー", "fujiya": "ふじや ペコちゃん ミルキー", "jiichiro": "じいちろう じーちろう 治一朗 バウムクーヘン", "sekishuan": "せきしゅうあん せきしゅう", "quilfaitbon": "キルフェ キルフェボン", "flo": "フロプレステージュパリ flo",
    "gourmetyatai": "しずおかごとうちぐるめやたい", "yonehachi": "よねはち おこわよねはち", "shunkado": "しゅんかどう", "tagonotsuki": "たごのつき 田子ノ月 田子の月もなか", "maisen": "まいせん とんかつまいせん まい先", "kamatora": "かまとら たくはいごぜん", "becks": "ベックス ベックスコーヒー becks", "crie": "カフェドクリエ cafedecrie クリエ",
    "sanmarco": "かれーはうすさんまるこ", "pal2": "ぱくぱく だいしょくどう", "kamafuku": "かまふく かまめしのかまふく", "sampoan": "さんぽうあん そばどころさんぽうあん", "kazokuan": "かぞくあん", "kaisenkazoku": "かぞくあん かいせんどんかぞくあん", "cafea": "カフェエー カフェエ ネッツ cafea", "steppin": "ステッピン",
}

# 「ファミレス」「ラーメン屋」のように、お店の種類で探したときに出すチェーン。料理の名前でもある言葉（ラーメンなど）は、メニューのほうで探す
KINDS = {
    "ファミレス ファミリーレストラン 洋食": "sawayaka saizeriya gusto cocos bikkuri bamiyan jonathan yumean dennys royalhost joyfull sato bigboy jollypasta aiya yohei sagami musashino chawan steakgusto bronco",
    "回転寿司 寿司屋 お寿司屋": "sushiro hamazushi kurasushi kappasushi totoya tokubei uogashi sunosuke",
    "牛丼屋 丼屋 丼もの": "sukiya yoshinoya matsuya nakau sutadon kandon tenya katsuya",
    "ファストフード ファーストフード ハンバーガー屋 バーガー屋": "mcdonalds mos kfc freshness zetteria subway burgerking wendys domdom gratefuls",
    "ラーメン屋": "kourakuen yamaokaya denmaru kagetsu tadokoro sugakiya rairaitei ichiran ippudo ramenexpress ajisen yokozuna makotoya kairikiya machida yurakuya bannai tenkaippin ichikakuya marugen ringerhut chanpon gomihattin",
    "うどん屋": "marugame hanamaru sukesan kyubeiya mingei kineya sagami",
    "そば屋 蕎麦屋": "yudetaro yudetaro1 ogiso sojibo shoan oraga sampoan kazokuan sagami",
    "とんかつ屋 かつ屋": "katsuan katsuya matsunoya sakura maisen",
    "からあげ屋": "karayama karayoshi gabuchiki nihonichi torisho tonkara",
    "天ぷら屋": "tenya hannosuke tempra tensei",
    "焼肉屋": "gyukaku ichiban amiyaki kshoen sumire anrakutei karubitaisho king gkshokudo yakikaru stamina nikukome",
    "しゃぶしゃぶ屋 鍋料理": "syabuyo onyasai kisoji yuzuan sato akakara",
    "居酒屋 飲み屋 焼き鳥屋": "toriki hakkenden uotami shirokiya warawara ginji yamauchi sennen fukufuku kushikatsu tengu uoman bungo bariyasu kabaya takohai akakara torina",
    "ステーキ屋 ステーキハウス": "asakuma ikinari bronco steakgusto bigboy pepper",
    "ハンバーグ屋": "sawayaka bikkuri ishigamaya bigboy bronco steakgusto",
    "イタリアン イタリア料理 パスタ屋": "saizeriya jollypasta kamakura goemon pietro olive vansan pisola vorno",
    "ピザ屋": "dominos pizzala pizzahut pisola vansan",
    "カレー屋": "cocoichi gogocurry sanmarco",
    "中華 中華料理 中華料理屋 餃子屋": "bamiyan gomihattin osakaohsho ohsho longhu hamayu ishimatsu hamataro hamataroeki shoronpo",
    "韓国料理": "sumire shijan kandon",
    "お好み焼き屋": "dohtonbori okonomihonpo",
    "たこ焼き屋": "gindaco takohai waratako",
    "弁当 お弁当 弁当屋 お弁当屋 持ち帰り テイクアウト お惣菜 惣菜": "hottomotto dondon tenjinya kamadoya yakitateya chikuya yonehachi kamafuku kamatora maisen",
    "カフェ 喫茶店 喫茶 コーヒーショップ": "komeda starbucks tullys doutor excelsior doutorkitchen stmarc ueshima coffeekan konas pronto becks crie kurashiki musashino cafea steppin nanas afternoontea bricco misdo",
    "ドーナツ屋": "misdo floresta",
    "ケーキ屋 洋菓子 洋菓子店 スイーツ店 お菓子屋": "chateraise cozy fujiya quilfaitbon flo jiichiro beardpapa manneken atamipurin",
    "和菓子 和菓子屋": "sekishuan tagonotsuki shunkado chateraise",
    "パン屋 ベーカリー": "vdf heartbread nogami stmarc bagel",
    "アイス屋 アイスクリーム屋": "br31",
    "タピオカ": "gongcha pearl karin",
    "定食屋 和食": "yayoiken ootoya sato yumean aiya sagami matsunoya yohei tengu mingei",
    "海鮮": "osakanadai osakanagin osakanahan osakanadon osakanabis osakanagpo kaisenkazoku uogashi sunosuke totoya",
    "食べ放題 バイキング ビュッフェ": "stamina syabuyo king yuzuan vorno happyvalley onyasai",
}


def words(cid):
    """探すときだけに使う言葉。yomi=読みと略称、kind=お店の種類。"""
    kind = " ".join(k for k, ids in KINDS.items() if cid in ids.split())
    return {**({"yomi": NAMES[cid]} if NAMES.get(cid) else {}), **({"kind": kind} if kind else {})}
