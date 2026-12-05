"""
Filter lsl_vocab_priority.csv to a demo-ready subset (~10-25% kept).
Uses exact-match on the lemma for nouns/adjectives/adverbs,
and prefix-match only for verb families.
Output: demo_vocab.csv
"""

import csv

# ── VERBS: keep if lemma starts with these verb roots ───────────────────────
# Only common everyday verb stems
VERB_PREFIXES = {
    # motion
    "aiziet","atnākt","ierasties","atgriezties","nonākt","pienākt",
    "iet","nākt","braukt","skriet","staigāt","peldēt","lidot",
    "celties","sēsties","stāties","mosties","gulēt",
    # communication
    "runāt","teikt","sacīt","jautāt","atbildēt","stāstīt","paskaidrot",
    "paziņot","ziņot","informēt","sazināties","sarunāties",
    "sarakstīties","rakstīt","lasīt","tulkot",
    # perception
    "redzēt","dzirdēt","just","justies","domāt","zināt","saprast",
    "atcerēties","aizmirst","pamanīt","ievērot",
    # basic needs
    "ēst","dzert","gulēt","atpūsties","mosties",
    "gatavot","cept","vārīt","ēdināt",
    "mazgāt","tīrīt","kārtot","sakārtot",
    # social
    "satikt","tikties","apmeklēt","apciemot","uzaicināt","aicināt",
    "sveicināt","pateikties","atvainoties","apsolīt","lūgt",
    "palīdzēt","atbalstīt","sadarboties","piedalīties","pievienoties",
    "strīdēties","vienoties","piekrist","atteikt","piedāvāt","prasīt",
    # work/school
    "strādāt","mācīties","mācīt","studēt","iemācīties","izmācīties",
    "darīt","padarīt","izdarīt","veikt","paveikt","sākt","beigt","turpināt",
    "taisīt","veidot","radīt","remontēt","salabot","būvēt",
    # commerce
    "pirkt","nopirkt","pārdot","maksāt","samaksāt","apmaksāt",
    "iegādāties","iegādāt","iznomāt","rezervēt","pasūtīt",
    "dot","atdot","saņemt","ņemt","atņemt","paņemt","ņemties",
    # health
    "slimot","sāpēt","ārstēties","ārstēt","veseļoties","atveseļoties",
    "operēt","vakcinēt","pārbaudīt","mērīt","nomērīt",
    # emotions
    "mīlēt","mīļot","priecāties","baidīties","dusmot","kautrēties",
    "smieties","raudāt","uztraukties","nomierināties","priecināt",
    # family
    "apprecēt","precēties","precēt","šķirties","dzimt","mirt","audzināt",
    # tech/modern
    "filmēt","fotografēt","rakstīt","izdrukāt","saglabāt","dzēst",
    "reģistrēties","pieteikties","ielogoties","autorizēties",
    "iesniegt","aizpildīt","parakstīt","apstiprināt",
    # movement/transport
    "braukt","aizbraukt","atbraukt","pārbraukt","vest","aizvest","atvest",
    "ceļot","doties","pārvietoties",
    # misc common
    "gaidīt","sagaidīt","vajadzēt","gribēt","varēt","mācēt","drīkstēt",
    "notikt","gadīties","atgadīties",
    "spēlēt","dejot","dziedāt","sportot","vingrot","trenēties","muzicēt",
    "gleznot","zīmēt","rokdarboties",
    "gatavot","baudīt","garšot","smaržot",
    "atvērt","aizvērt","ielikt","izņemt","uzlikt","noņemt","mainīt",
    "atrast","zaudēt","atstāt","nest","sūtīt","nogādāt",
    "dalīt","dalīties","sadalīt","apvienot","vienot","savienot",
    "nolemt","izvēlēties","lemt",
    "interesēties","sekot","vērot","skatīties","klausīties",
    "čatot","komentēt","publicēt","dalīties",
}

# ── NOUNS / ADJECTIVES / ADVERBS: strict exact match only ──────────────────
KEEP_EXACT = {
    # pronouns
    "es","tu","viņš","viņa","mēs","jūs","viņi","viņas",
    "mans","tavs","mūsu","jūsu","viņu","savs",
    "šis","šī","tas","tā","šie","šīs","tie","tās",
    "kurš","kura","kas","ko","kam","kā","kur","kad","kāpēc",
    "visi","visas","viss","visa","katrs","katra",
    "cits","cita","daži","dažas","daudz","maz","vairāk","mazāk",
    "kāds","kāda","nekāds","nekāda","kaut","nekur","visur","kaut kur",
    # people — general
    "cilvēks","cilvēki","persona","zēns","meitene","meita","dēls",
    "vīrs","sieva","vīrietis","sieviete","puisis","jaunietis","jauniete",
    # family
    "māte","tēvs","vecāki","brālis","māsa","ģimene","ģimenes",
    "vectēvs","vecmāmiņa","vecāmāte","vecatēvs",
    "onkulis","tante","brāļadēls","brāļameita","māsadēls","māsasmeita",
    "mazbērns","mazbērni","mazmeita","mazdēls",
    "sieva","vīrs","laulātais","laulātā",
    "bērns","bērni","zīdainis","mazulis",
    # professions
    "ārsts","ārste","mediķis","medicīnas māsa","māsiņa",
    "jurists","juriste","advokāts","tiesnesis",
    "policists","policiste","ugunsdzēsējs",
    "skolotājs","skolotāja","audzinātājs","audzinātāja",
    "students","studente","skolēns","skolēna","audzēknis",
    "direktors","direktore","vadītājs","vadītāja","priekšnieks","priekšniece",
    "darbinieks","darbiniece","strādnieks","strādniece",
    "tulks","tulkotājs","tulkotāja","interprets","interpretators",
    "tirgotājs","pārdevējs","pārdevēja",
    "sportists","sportiste","mākslinieks","māksliniece","mūziķis",
    "dziedātājs","dziedātāja","aktieris","aktrise",
    # body
    "galva","seja","acis","acs","ausis","auss","deguns","mute","lūpas","zobi","mēle",
    "kakls","plecs","pleci","roka","rokas","pirksts","pirksti","nags","nagi",
    "krūtis","vēders","mugura","kāja","kājas","celis","ceļi","pēda","pēdas",
    "āda","mati","sirds","plaušas","kuņģis","aknas","nieres",
    "smadzenes","asinis","kauls","kauli","muskuļi","cīpsla",
    "seja","piere","vaigu","zods","kakla","pleca","elkoņi",
    # health
    "slimība","veselība","slimnīca","klīnika","poliklīnika",
    "ārstēšana","ārstēšanās","operācija","trauma","brūce",
    "drudzis","temperatūra","sāpes","iesnas","klepus",
    "alerģija","diabēts","astma","infekcija","vīruss",
    "medikamenti","zāles","tabletes","recepte","recepšu",
    "insulīns","vitamīns","antibiotika",
    "spiediens","pulss","analīzes","pārbaude",
    "palīdzība","ātrā palīdzība","neatliekamā palīdzība",
    "nelaime","negadījums","avārija","trauma",
    # food
    "maize","piens","siers","ola","gaļa","zivis","vistas","cūkgaļa","liellopa gaļa",
    "augļi","auglis","dārzeņi","dārzenis","kartupeļi","kartupelis",
    "tomāti","tomāts","gurķis","kāposts","burkāns","sīpols","ķiploks",
    "rīsi","makaroni","putra","zupa","salāti","biezenis",
    "sviests","eļļa","cukurs","sāls","pipari","garšviela",
    "ola","olas","biezpiens","jogurts","krējums","skābais krējums",
    "ābols","bumbieris","apelsīns","banāns","vīnogas","zemene","avene",
    "ūdens","tēja","kafija","sula","piens","alus","vīns","limonāde",
    "brokastis","pusdienas","vakariņas","uzkodas","deserts","kūka","cepums","maizīte",
    "ēdiens","maltīte","recepte","gatavošana",
    # places
    "māja","dzīvoklis","istaba","virtuve","guļamistaba","vannas istaba",
    "tualete","koridors","bēniņi","pagrabs","pagalms","dārzs",
    "skola","universitāte","darbs","birojs","veikals","tirgus",
    "slimnīca","aptieка","aptieka","bibliotēka","parks","stadions",
    "baznīca","teātris","kino","muzejs","koncertzāle",
    "pilsēta","lauki","ciems","iela","ceļš","tilts","laukums",
    "stacija","lidosta","osta","robeža",
    "Rīga","Latvija","Eiropa",
    "restorāns","kafejnīca","bārs","veikals","tirgus","centrs",
    # transport
    "auto","automašīna","mašīna","autobuss","tramvajs","trolejbuss",
    "vilciens","kuģis","lidmašīna","helikopters",
    "velosipēds","motorollers","motocikls","taksis",
    "ceļojums","brauciens","atvaļinājums","ekskursija",
    "degviela","benzīns","degvielas uzpilde",
    "ceļš","šoseja","iela","maģistrāle","tunelis","tilts",
    # time
    "laiks","diena","nakts","rīts","vakars","pusdiena","pusnakts",
    "rīts","agrs rīts","vēls vakars",
    "nedēļa","mēnesis","gads","gadsimts",
    "pirmdiena","otrdiena","trešdiena","ceturtdiena","piektdiena","sestdiena","svētdiena",
    "janvāris","februāris","marts","aprīlis","maijs","jūnijs",
    "jūlijs","augusts","septembris","oktobris","novembris","decembris",
    "stunda","minūte","sekunde","pulkstenis","laiks",
    # money & work
    "nauda","cena","alga","atalgojums","maksājums","rēķins","kvīts","nodoklis",
    "banka","konts","kredīts","aizdevums","budžets","finanses",
    "darbs","profesija","amats","uzņēmums","firma","organizācija","iestāde",
    "līgums","dokuments","pase","apliecība","vīza","reģistrācija",
    # education
    "skola","universitāte","klase","stunda","mācību stunda",
    "eksāmens","pārbaudījums","ieskaite","diplomdarbs",
    "grāmata","burtnīca","zīmulis","pildspalva",
    "mācības","izglītība","zināšanas","prasme",
    "valoda","latviešu valoda","angļu valoda","vācu valoda","krievu valoda",
    "zīmju valoda","latvijas zīmju valoda","lsv",
    "alfabēts","gramatikas","vārds","teikums","skaitlis",
    # tech & communication
    "tālrunis","mobilais","viedtālrunis","telefons",
    "dators","klēpjdators","planšete","ekrāns","klaviatūra",
    "internets","mājaslapa","e-pasts","e-paraksts",
    "vēstule","ziņa","zvans","video zvans",
    "sociālie tīkli","lietotnе","lietotne","programma",
    # emotions & abstract
    "prieks","bēdas","dusmas","bailes","mīlestība","draudzība","naids","cieņa",
    "laime","nelaime","veiksme","neveiksme",
    "problēma","risinājums","palīdzība","atbalsts","padomi","padoms",
    "sapnis","mērķis","iespēja","izvēle","lēmums",
    "brīvība","tiesības","pienākums","atbildība",
    "viedoklis","arguments","diskusija","jautājums","atbilde",
    # culture & leisure
    "sports","kultūra","māksla","mūzika","dziesma","dziesmas",
    "filma","grāmata","teātris","izstāde","koncerts","izrāde",
    "hobijs","spēle","rotaļa","brīvais laiks",
    "draugi","ballīte","svētki","dzimšanas diena","kāzas","jubileja",
    "fotoaparāts","attēls","video","audio",
    # nature & environment
    "saule","mēness","zvaigznes","debesis","gaiss","ūdens","uguns","zeme",
    "lietus","sniegs","vējš","vētra","sals","siltums","silts","aukstums",
    "mežs","jūra","ezers","upe","kalns","lauks","pļava","dārzs","parks",
    "koks","zieds","ziedi","zāle","augs","augi",
    "dzīvnieks","suns","kaķis","zirgs","govs","putns","zivs",
    "vide","ekosistēma","daba","klimats",
    # numbers
    "nulle","viens","divi","trīs","četri","pieci","seši","septiņi","astoņi","deviņi","desmit",
    "vienpadsmit","divpadsmit","trīspadsmit","četrpadsmit","piecpadsmit",
    "divdesmit","trīsdesmit","četrdesmit","piecdesmit",
    "sešdesmit","septiņdesmit","astoņdesmit","deviņdesmit",
    "simts","tūkstotis","miljons","miljards",
    "pirmais","otrais","trešais","ceturtais","piektais",
    "puse","trešdaļa","ceturtdaļa",
    # conjunctions / particles / prepositions
    "un","vai","bet","jo","tāpēc","tātad","arī","pat","jau","vēl","gan",
    "ar","bez","no","uz","par","pie","pēc","pirms","pret","līdz","caur","starp",
    "iekšā","ārā","priekšā","aizmugurē","blakus","tuvumā",
    "šeit","tur","nekur","visur","kaut kur",
    "tagad","vakar","šodien","rīt","drīz","vēlāk","agrāk","vienmēr","nekad","dažreiz","bieži",
    "jā","nē","varbūt","protams","noteikti","diemžēl","lūdzu","paldies","atvainojiet",
    "ļoti","diezgan","gandrīz","tikpat","tomēr","tikai","arī","joprojām",
    "tā","tā kā","tādēļ","tāpēc","tomēr","taču","lai","ja","kad","kamēr",
    "labi","slikti","ātri","lēni","skaļi","klusi","daudz","maz","kopā",
    # adjectives
    "labs","slikts","liels","mazs","garš","īss","jauns","vecs",
    "skaists","neglīts","stiprs","vājš","ātrs","lēns","gudrs","muļķīgs",
    "karsts","auksts","silts","vēss","svaigs",
    "salds","skābs","rūgts","sāļš","pikants","garšīgs",
    "balts","melns","sarkans","zils","zaļš","dzeltens","oranžs","brūns","pelēks","rozā","violets",
    "draudzīgs","laipns","dusmīgs","priecīgs","bēdīgs","laimīgs","nelaimīgs",
    "noguris","izsalcis","slāpīgs","miegains","slims","vesels",
    "svarīgs","interesants","garlaicīgs","grūts","viegls","vienkāršs","sarežģīts",
    "dārgs","lēts","bezmaksas","par brīvu",
    "tuvs","tāls","kreisais","labais",
    "pirmais","pēdējais","vienīgais",
    "pareizs","nepareizs","taisns","greizs",
    "atvērts","aizvērts","brīvs","aizņemts","pieejams","nepieejams",
    "gatavs","pabeigts","iespējams","vajadzīgs","nepieciešams",
    "drošs","bīstams","veselīgs","kaitīgs",
    "skaļš","kluss","trokšņains",
    "traks","normāls","īpašs","parasts","dīvains",
    "jauns","moderna","moderns","vecs","antīks",
    "augsts","zems","plats","šaurs","smags","viegls","tukšs","pilns",
    "nedzirdīgs","dzirdīgs","neredzīgs","invalīds",
    "latvietis","latviska","latvisks",
    "publisks","privāts","valstisks","starptautisks",
    "sociāls","ekonomisks","politisks","kultūras",
    "attāls","tuvs","blakus esošs",
    # LSL specific
    "nedzirdīgais","kurls","kurla","zīme","zīmes","roka","rokas",
    "komunikācija","saziņa","tulkošana","interpretācija",
    # currency
    "eiro","cents","lats","santīms","dolārs",
}

# ── NOUN PREFIXES: common noun families worth keeping in full ────────────────
NOUN_PREFIXES = {
    "ģimen","laulīb","precīb","kāz","šķirīb",
    "bērn","māt","tēv","brāl","māsas","māsasd",
    "draudz","kaimiņ","kolēģ","vecāk",
    "māj","mājas","mājasl",
    "mācīb","skol","studij",
    "valod","valodnie",
    "slimnīc","aptiek","veikāl","veikals",
    "darb","darbinieb","darbiniek",
    "pusdiena","brokastot","vakariņ",
    "kaimiņ","draudzen","draudziņ",
    "nedzirdīb","dzirdīb",
    "ģimen","ģimenes",
    "sportieb","sportist",
    "pilsēt","lauksaim",
}

def should_keep(word, pos):
    w = word.strip().lower()
    if len(w) <= 1:
        return False

    # For verbs: check if the lemma starts with any of the verb roots we keep
    if "Darbības vārds" in pos:
        for root in VERB_PREFIXES:
            if w == root.lower() or w.startswith(root.lower()):
                return True
        return False

    # exact match (works for all POS)
    if w in KEEP_EXACT:
        return True

    # noun prefix match
    if "Lietvārds" in pos:
        for pref in NOUN_PREFIXES:
            if w.startswith(pref.lower()):
                return True

    return False


with open("lsl_vocab_priority.csv", encoding="utf-8", newline="") as fin, \
     open("demo_vocab.csv", "w", encoding="utf-8", newline="") as fout:

    reader = csv.reader(fin)
    writer = csv.writer(fout)

    header = next(reader)
    writer.writerow(header)

    kept = 0
    dropped = 0
    pos_kept = {}
    for row in reader:
        if not row:
            continue
        word = row[0].strip()
        pos = row[1].strip() if len(row) > 1 else ""
        if should_keep(word, pos):
            writer.writerow(row)
            kept += 1
            pos_kept[pos] = pos_kept.get(pos, 0) + 1
        else:
            dropped += 1

total = kept + dropped
print(f"Kept:    {kept:,}  ({100*kept/total:.1f}%)")
print(f"Dropped: {dropped:,}  ({100*dropped/total:.1f}%)")
print(f"POS breakdown: {pos_kept}")
print(f"Output:  demo_vocab.csv")
