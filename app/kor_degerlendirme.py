"""I3 – kör değerlendirme (IK-POL-05 Madde 5): puanlama modeline giden aday cevaplarından kimlik ipuçları çıkarılır.

Yalnız MODELE giden metin maskelenir; veritabanındaki cevap değişmez, İK uzmanı aslını görür.

Maskelenenler: "adım …/ben …" tanıtma kalıpları, ad listesindeki adlar, 81 il (ve yaygın kısa adları), memleket ve
doğum yeri kalıpları, yaş/doğum yılı, cinsiyet ve medeni durum belirten ifadeler.

Ad listeleri elle derlenmiş, Türkiye'de yaygın adlardır; resmî bir istatistik (NVİ/TÜİK) dökümü değildir ve eksiksiz
değildir. Listede olmayan bir ad yalnız "adım …" kalıbıyla yakalanır. Sözlük anlamı da olan ad ve il adları (Deniz,
Güven, Ordu, Ağrı…) yanlış maskelemeyi önlemek için yalnız cümle ortasında büyük harfle yazıldığında (ya da tanıtma
kalıbında) maskelenir.
"""
import re
import unicodedata

from .metin import kucuk

ETIKET = "[KİŞİSEL BİLGİ]"


def _kume(metin: str) -> frozenset[str]:
    return frozenset(kucuk(a) for a in metin.split())


KADIN_ADLARI = _kume("""
Ada Adalet Ahsen Aleyna Alara Alev Aliye Almila Arife Arzu Asena Aslı Aslıhan Asiye Asuman Ayça Ayçin Ayfer Aygül
Aylin Aynur Ayperi Aysel Aysun Ayşe Ayşegül Ayşen Ayşenur Aytül Azra Bahar Banu Başak Begüm Belgin Belinay Belma
Beren Berfin Berivan Berna Berrak Berrin Beste Betül Beyza Birgül Birsen Buket Burcu Büşra Canan Cansel Cansu Cemile
Ceren Ceyda Ceylan Çağla Çiğdem Defne Demet Deniz Derya Didem Dilan Dilara Dilek Dilşad Duru Duygu Ebru Ece Ecem
Ecrin Eda Edanur Ela Elçin Elif Elvan Emel Emine Emira Esin Esra Eylül Ezgi Fadime Fatma Fatmanur Feride Feriha
Fethiye Feyza Figen Filiz Fulya Funda Gamze Gaye Gizem Gonca Gökçe Gönül Gülay Gülbahar Gülben Gülcan Gülçin Gülden
Gülen Güler Gülfem Gülhan Gülizar Güllü Gülnur Gülperi Gülsen Gülseren Gülsüm Gülşah Gülşen Güneş Hacer Hafize Hale
Halime Hande Hanife Hasibe Hatice Havva Hayriye Hazal Helin Hilal Hülya Hümeyra Irmak Işıl Işık İclal İlayda İlknur
İnci İpek İrem Kader Kamile Kardelen Kerime Kevser Kiraz Kübra Lale Lamia Leman Lerzan Leyla Mahinur Makbule Medine
Mehtap Melahat Melek Melike Melis Melisa Meltem Meral Merve Meryem Mine Miray Mualla Muazzez Mukadder Münevver Müge
Müjde Müjgan Mürüvvet Nagihan Naile Nalan Naz Nazan Nazlı Nebahat Necla Nehir Neriman Nermin Neslihan Nesrin Neşe
Nevin Nevriye Nida Nihal Nihan Nil Nilay Nilgün Nilüfer Nisa Nur Nuray Nurcan Nurdan Nurgül Nurhan Nursel Nurten
Özge Özgül Özlem Pelin Pembe Perihan Pınar Rabia Rahime Rana Rukiye Rüya Saadet Sabiha Sabriye Safiye Saliha
Sanem Sare Seda Sedef Seher Selda Selen Selin Selma Semanur Semiha Semra Sena Serap Seray Serpil Sevcan Sevda Sevgi
Sevil Sevilay Sevim Sevinç Sevtap Sibel Sıla Sinem Songül Sude Sudenaz Suna Sultan Sümeyra Sümeyye Şadiye Şahika
Şebnem Şehnaz Şengül Şermin Şerife Şeyda Şeyma Şule Tansu Tuba Tuğba Tuğçe Tülay Tülin Türkan Ulviye Ümmü Ümran
Vildan Yağmur Yaren Yasemin Yelda Yeliz Yeşim Yıldız Yonca Yurdagül Zahide Zehra Zekiye Zeliha Zerrin Zeynep Züleyha
Zübeyde Zümra
""")

ERKEK_ADLARI = _kume("""
Abdullah Abdulkadir Abdurrahman Adem Adil Adnan Ahmet Akif Akın Alaattin Ali Alican Alper Alperen Altan Anıl Aras
Arda Arif Atakan Atilla Aydın Aykut Ayhan Aziz Bahadır Bahattin Baki Baran Barbaros Barış Bartu Batıkan Batuhan
Bayram Bedirhan Bekir Berat Berk Berkan Berkay Bertan Beytullah Bilal Birkan Bora Buğra Bünyamin Burak Burhan
Bülent Caner Cafer Cahit Can Celal Celalettin Cemal Cemil Cengiz Cesur Cevat Cevdet Ceyhun Cihan Cihat Coşkun
Cuma Cumali Cüneyt Çağan Çağatay Çağlar Çağrı Çetin Çınar Davut Demir Deniz Derviş Devrim Dinçer Doğan Doğukan
Dursun Durmuş Ebubekir Ediz Efe Ege Ekrem Emin Emir Emirhan Emrah Emre Ender Enes Engin Ensar Enver Eray Ercan
Erdal Erdem Erdinç Erdoğan Eren Ergün Erhan Erkan Erkin Erol Ersin Ertan Ertuğrul Eşref Ethem Eyüp Fadıl Faruk
Fatih Fazlı Ferdi Ferhat Feridun Ferit Fevzi Fikret Fikri Furkan Galip Gani Gazi Giray Göksel Gökay Gökhan Görkem
Gürbüz Gürkan Gürsel Güven Güray Hacı Hakan Hakkı Halil Haluk Halit Hamdi Hamit Hamza Harun Hasan Hayati Haydar
Hayrettin Hazım Hikmet Hilmi Hulusi Hüseyin Hüsnü Irfan Işıtan İbrahim İdris İhsan İlhami İlhan İlker İlyas İmran
İrfan İsa İshak İskender İslam İsmail İsmet İzzet Kaan Kadir Kadri Kamil Kamuran Kazım Kemal Kenan Kerem Kerim
Kıvanç Koray Korhan Köksal Kubilay Kudret Kürşat Latif Levent Lokman Lütfi Mahir Mahmut Mazlum Mehmet Melih Mert
Mertcan Mesut Metehan Metin Mevlüt Mikail Mithat Muammer Muhammed Muhammet Muharrem Muhittin Muhsin Muhterem Murat
Musa Mustafa Mutlu Muzaffer Mücahit Müfit Mümin Münir Mürsel Nabi Naci Nadir Nafiz Nail Namık Nazım Nazmi Necati
Necdet Necip Necmettin Necmi Nedim Nejat Nevzat Nihat Niyazi Nizamettin Numan Nuri Nurettin Nurullah Oğuz Oğuzhan
Okan Oktay Olcay Onat Onur Orçun Orhan Orkun Osman Ozan Ömer Önder Özcan Özdemir Özer Özgür Özkan Polat Rahmi
Ramazan Rasim Rauf Recai Recep Refik Remzi Resul Rıdvan Rıfat Rıza Ruhi Rüstem Sabahattin Sabri Sadık Sadullah
Saffet Sait Salih Salim Sami Samet Savaş Sebahattin Seçkin Sedat Sefa Selahattin Selami Selçuk Selim Semih Serdar
Serhan Serhat Serkan Sertaç Servet Seyfettin Seyit Sezai Sezer Sezgin Sinan Soner Suat Süleyman Sümer Şaban Şahin
Şakir Şamil Şemsettin Şener Şenol Şeref Şerif Şevket Şükrü Taha Tahir Tahsin Talha Talip Tamer Taner Tanju Tarık
Tayfun Tayfur Taylan Tayyip Tekin Temel Teoman Tevfik Timur Tolga Tolgahan Tugay Tuna Tunahan Tuncay Tuncer Turan
Turgay Turgut Turhan Türker Ufuk Uğur Ulaş Umut Utku Ünal Ünsal Vahit Vedat Vefa Veli Veysel Volkan Yahya Yakup
Yalçın Yasin Yaşar Yavuz Yener Yetkin Yiğit Yıldırım Yılmaz Yunus Yusuf Yüksel Zafer Zahit Zeki Zekeriya Ziya
""")

IL_ADLARI = _kume("""
Adana Adıyaman Afyonkarahisar Ağrı Aksaray Amasya Ankara Antalya Ardahan Artvin Aydın Balıkesir Bartın Batman
Bayburt Bilecik Bingöl Bitlis Bolu Burdur Bursa Çanakkale Çankırı Çorum Denizli Diyarbakır Düzce Edirne Elazığ
Erzincan Erzurum Eskişehir Gaziantep Giresun Gümüşhane Hakkari Hatay Iğdır Isparta İstanbul İzmir Kahramanmaraş
Karabük Karaman Kars Kastamonu Kayseri Kilis Kırıkkale Kırklareli Kırşehir Kocaeli Konya Kütahya Malatya Manisa
Mardin Mersin Muğla Muş Nevşehir Niğde Ordu Osmaniye Rize Sakarya Samsun Siirt Sinop Sivas Şanlıurfa Şırnak
Tekirdağ Tokat Trabzon Tunceli Uşak Van Yalova Yozgat Zonguldak Afyon Antep Urfa Maraş İzmit Antakya
""")

# Gündelik sözcükle aynı yazılan adlar/iller: cümle başında ya da küçük harfle görüldüğünde maskelenmez
_BELIRSIZ = _kume("""
ada adalet ağrı ahsen alev ali arzu aziz bahar baki barış bayram cafer can cemal cuma cesur çınar demir deniz derya
devrim dilek doğan durmuş duru duygu ege emin emine emir eylem eren ender engin erkin gani gazi güler gül güneş
güven gönül hale hayati hikmet ışık ilk inci irmak istek kader kamil kerim kiraz kudret lale latif melek mine mutlu
nadir nail naz nazlı nehir neşe nil nur onur ordu ozan özer özgür pembe rana ramazan rüya sabri sadık salim sami
savaş sefa sena seher sevda sevgi sevim sevinç sevil sıla sultan suna şahin şeref tamer tekin temel tuna turan uğur
ufuk umut ünal van vefa veli yağmur yalçın yasin yaşar yaren yavuz yetkin yıldırım yıldız yılmaz yüksel zafer zeki
ziya batman bolu muş kars sinop tokat uşak aydın güller sümer beste buket demet defne ece eda ela ipek sanem sare
""")

_AD_LISTESI = KADIN_ADLARI | ERKEK_ADLARI
_H = "A-Za-zÇĞİÖŞÜçğıöşüâîûÂÎÛ"
_SOZCUK = re.compile(rf"[{_H}]+(?:['’][{_H}]+)?")
# İl adına bitişik (kesmesiz) gelen, yeri gösteren ekler
_IL_EKI = re.compile(r"(?:(?:de|da|den|dan|te|ta|ten|tan)(?:ki)?|l[iıuü](?:y[iıuü][mz]|lar|ler)?)?")

_K = r"[a-zçğıöşüâîû]"
_SAYI_SOZCUK = r"(?:on|yirmi|otuz|kırk|elli|altmış|bir|iki|üç|dört|beş|altı|yedi|sekiz|dokuz)"
_YAS = rf"(?:\d{{1,2}}|{_SAYI_SOZCUK}(?:\s+{_SAYI_SOZCUK})?)"
_CINSIYET = r"(?:anne|baba|kadın|erkek|bayan|bay|hanımefendi|beyefendi|kız|oğlan)"
# Küçük harfli (uzunluğu korunmuş) metinde aranan ifade kalıpları; eşleşmenin tamamı maskelenir
_KALIPLAR = [re.compile(p) for p in (
    rf"\b{_YAS}\s+yaşınday(?:ım|dım)\b",
    rf"\b{_YAS}\s+yaşında(?=\s+(?:bir\s+)?{_CINSIYET}\b)",
    r"\byaşım(?:\s+ise)?\s+\d{1,2}\b",
    r"\b(?:19|20)\d{2}\s*(?:yılı\s+)?(?:doğumluyum|doğumlu\b|yılında\s+doğdum)",
    rf"(?:{_K}+['’]?(?:de|da|te|ta)\s+)(?:doğdum|doğup\s+büyüdüm|büyüdüm)\b",
    rf"{_K}+['’](?:l[iıuü]y[iıuü]m|l[iıuü]y[iıuü]z)\b",
    rf"{_K}+['’](?:dan|den|tan|ten)(?:ım|im)\b",
    rf"{_K}+\s+doğumluyum\b",
    rf"\b(?:bir\s+)?{_CINSIYET}\s+(?:olarak|olduğum\s+için|olduğumdan|gözüyle)\b",
    rf"\b(?:bir\s+)?(?:anneyim|babayım|kadınım|erkeğim|bayanım)\b",
    r"\b(?:evliyim|bekarım|bekârım|hamileyim|boşandım|dulum)\b",
    r"\baskerliğimi\b|\baskerden\s+yeni\b",
)]
_TANITMA = re.compile(r"\b(?:benim\s+)?(?:adım|ismim)(?:\s+ise)?\s+|\bben\s+(?:ise\s+)?")


def _govde(sozcuk: str) -> str:
    return re.split(r"['’]", sozcuk)[0]


def _cumle_basi(metin: str, konum: int) -> bool:
    once = metin[:konum].rstrip(" \t\"'“”‘’(*_-")
    return not once or once[-1] in ".!?:\n"


def _tanitma_araliklari(metin: str, k: str) -> list[tuple[int, int]]:
    """'adım X Y' ve 'ben X Y' kalıplarındaki ad ve soyad."""
    araliklar = []
    for m in _TANITMA.finditer(k):
        acik = "ad" in m.group() or "ism" in m.group()  # "adım X": X listede olmasa da addır
        sozcukler, konum = [], m.end()
        while len(sozcukler) < 3:
            s = _SOZCUK.match(metin, konum)
            if not s:
                break
            ad = kucuk(_govde(s.group()))
            if not sozcukler:
                buyuk = s.group()[0].isupper()
                listede = ad in _AD_LISTESI and (buyuk or ad not in _BELIRSIZ)
                if not (listede or (acik and ad not in {"ve", "da", "de", "adım"} and buyuk)):
                    break
            elif not s.group()[0].isupper():
                break
            sozcukler.append(s)
            if "'" in s.group() or "’" in s.group() or metin[s.end():s.end() + 1] != " ":
                break
            konum = s.end() + 1
        araliklar += [(s.start(), s.start() + len(_govde(s.group()))) for s in sozcukler]
    return araliklar


def _ad_il_araliklari(metin: str) -> list[tuple[int, int]]:
    araliklar = []
    for s in _SOZCUK.finditer(metin):
        ham = _govde(s.group())
        ad, buyuk = kucuk(ham), ham[0].isupper()
        kesmeli = len(ham) < len(s.group())
        il = next((i for i in IL_ADLARI if ad.startswith(i) and _IL_EKI.fullmatch(ad[len(i):])), None)
        belirsiz = (il or ad) in _BELIRSIZ
        ortada = buyuk and not _cumle_basi(metin, s.start())
        if il and (not belirsiz or ortada or (buyuk and kesmeli)):
            araliklar.append((s.start(), s.start() + len(ham)))
        elif ad in _AD_LISTESI and buyuk and (not belirsiz or ortada):
            araliklar.append((s.start(), s.start() + len(ham)))
    return araliklar


def kimlik_maskele(metin: str) -> str:
    """Kimlik ipuçlarını ETIKET ile değiştirir; bitişik parçalar tek etikette birleşir."""
    if not metin:
        return metin
    metin = unicodedata.normalize("NFC", metin)
    k = kucuk(metin)  # NFC sonrası uzunluk korunur: konumlar iki metinde aynıdır
    araliklar = [m.span() for p in _KALIPLAR for m in p.finditer(k)]
    araliklar += _tanitma_araliklari(metin, k) + _ad_il_araliklari(metin)
    if not araliklar:
        return metin
    birlesik: list[list[int]] = []
    for bas, son in sorted(araliklar):
        if birlesik and not metin[birlesik[-1][1]:bas].strip():  # örtüşen ya da yalnız boşlukla ayrılan
            birlesik[-1][1] = max(birlesik[-1][1], son)
        else:
            birlesik.append([bas, son])
    for bas, son in reversed(birlesik):
        metin = metin[:bas] + ETIKET + metin[son:]
    return metin
