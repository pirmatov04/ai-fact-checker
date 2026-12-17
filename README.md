# AI Fact Checker

Internetdagi matnlarda uchraydigan tekshiriladigan faktik da'volarni ishonchli
manbalar bilan taqqoslaydigan, manba iqtiboslarini va gallyutsinatsiya xavfini
ko‘rsatadigan CLI loyiha. Tekshiruv xulosasi yakuniy haqiqat emas: foydalanuvchi
manbalarni ochib, kontekstini mustaqil tekshirishi kerak.

## Arxitektura

```text
Matn yoki fayl
     |
     v
Da'volarni ajratish (Gemini, ko‘pi bilan 3)
     |
     v
RAG qidiruvi (Tavily, faqat trusted_domains.json)
     |
     v
Dalillarga tayangan xulosa (Gemini)
     |
     v
Gallyutsinatsiya guard
  +-- kod: source_id va quote mosligi
  +-- LLM: reasoning/verdict grounding auditi
     |
     v
CLI hisoboti + ixtiyoriy JSON
```

## O‘rnatish

Python 3.10 yoki yangiroq versiya kerak.

```powershell
cd fact_checker
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

`GEMINI_API_KEY` kalitini [Google AI Studio](https://aistudio.google.com/) dan,
`TAVILY_API_KEY` kalitini esa Tavily hisobingizdan oling va `.env` fayliga kiriting.
`GEMINI_MODEL` qiymati orqali modelni o‘zgartirish mumkin (standart:
`gemini-2.5-flash`). API kalitlarini repozitoriyga qo‘shmay, faqat `.env` faylida
saqlang. CLI ikkala kalit mavjudligini ish boshlashdan oldin tekshiradi.

Gemini bepul tarifidagi so‘rov cheklovi `429` xatosi bilan qaytsa, dastur 15, 30
va 45 soniya kutib, jami to‘rt martagacha qayta urinadi.

## Ishga tushirish

```powershell
python main.py "Jahon sog‘liqni saqlash tashkiloti 1948-yilda tashkil etilgan."
python main.py --file examples/sample_inputs.txt --json results/check.json
```

`--file` va matn argumentidan bittasini bering. `--json` berilsa, inson o‘qiydigan
hisobot bilan birga to‘liq natija JSON faylga yoziladi. Testlar API kalitlarisiz:

```powershell
python -m pytest -q
```

## Veb interfeys

Loyiha ildizida quyidagi buyruqni ishga tushiring:

```powershell
streamlit run streamlit_app.py
```

Ilova odatda `http://localhost:8501` manzilida ochiladi. CLI va web interfeys
bir xil `check_text()` pipeline'idan foydalanadi; tekshiruv mantig‘ini o‘zgartirmaydi.

## Bitta HTML faylini ulash

`fact_checker.html` ichida sahifa dizayni, CSS va JavaScript joylashgan. HTML
fayl Gemini yoki Tavily kalitlarini o‘z ichiga olmaydi; u tekshiruvni shu
loyihadagi backendga yuboradi. Backend esa CLI va Streamlit bilan bir xil
`check_text()` pipeline'ini ishlatadi.

Mahalliy sinov uchun `.env` faylida Gemini, Tavily va
`FACT_CHECKER_ACCESS_CODE` qiymatlarini sozlang, so‘ng:

```powershell
.\.venv\Scripts\python.exe -m uvicorn api:app --reload --port 8000
```

`fact_checker.html` faylini brauzerda ochib, “Server ulanishi va kirish kodi”
bo‘limiga `http://localhost:8000` hamda kirish kodini kiriting. Deploy qilinganda
backend URL manzilini HTML sahifasidagi shu maydonga kiriting. Backend URL va
kirish kodi foydalanuvchi tomonidan kiritiladi; kirish kodi brauzerda
saqlanmaydi.

Render’ga joylashtirish uchun repozitoriyni Render’ga ulang va Blueprint sifatida
`render.yaml` ni tanlang. Render xizmat sozlamalarida `GEMINI_API_KEY`,
`TAVILY_API_KEY` va uzun, tasodifiy `FACT_CHECKER_ACCESS_CODE` ni maxfiy
environment variable sifatida kiriting; `.env` yoki API kalitlarini HTML ichiga
joylamang. Deploy tugagach, `https://<xizmat-nomi>.onrender.com` backend URL’ini
HTML’da kiriting. Boshqa foydalanuvchiga HTML faylni va kirish kodini alohida,
xavfsiz kanal orqali bering. Render bepul rejasida xizmat uyqudan uyg‘onishi
uchun birinchi so‘rov biroz vaqt olishi mumkin.

## Prompt muhandisligi texnikalari

| Texnika | Qo‘llanishi |
|---|---|
| Rol berish | Modelga professional fakt tekshiruvchi roli beriladi. |
| Vazifani bo‘lish | Da'vo ajratish, tekshirish va audit mustaqil promptlarda. |
| Raqamlangan qoidalar | Manba chegarasi, verdict va iqtibos talablari aniq. |
| Few-shot | Da'vo ajratish promptida bitta kirish/chiqish namunasi. |
| Cheklangan chiqish | Har bosqich qat'iy JSON sxemasi talab qiladi. |
| Grounding | Xotiradan foydalanmaslik va faqat keltirilgan manbalarga tayanish. |
| Ikki qatlamli audit | Kod iqtibosni tekshiradi, LLM mazmuniy moslikni tekshiradi. |

Model ichki bosqichli tahlilni bajarishi so‘raladi, ammo fikrlash zanjirini
oshkor qilmaydi; foydalanuvchiga qisqa asoslantirish qaytariladi.

## Namuna natija shakli

```text
1. Da'vo: ...
   Xulosa: TO‘G‘RI
   Ishonch: 92%
   Izoh: Keltirilgan manba da'voni tasdiqlaydi.
   Iqtibos [1 / supports]: “...”
   Manba [1]: ... — https://...
```

Haqiqiy verdict va ishonch qidiruv natijalari hamda API javoblariga bog‘liq;
namuna natija kafolatlangan emas.

## Cheklovlar va kelajak rejalari

- Faqat Tavily qaytargan, ro‘yxatga kiritilgan domenlardan qidiradi; ro‘yxatni
  `data/trusted_domains.json` da boshqarish mumkin.
- Domen filtri manbaning mazmuni to‘g‘riligini kafolatlamaydi. Qidiruv natijasi
  qisqa yoki eskirgan bo‘lishi mumkin; iqtibos mavjudligi da'vo isbotlandi degani emas.
- LLM auditi ham xato qilishi mumkin. Muammoli dalil topilsa xulosa
  `UNVERIFIABLE` ga tushiriladi, biroq auditning o‘zi mukammal kafolat emas.
- Qidiruv natijalari claim boshiga cheklangan; vaqt, til va manba qamrovi
  xulosaga ta'sir qiladi.
- Kelgusida ko‘p tilli claim normalizatsiyasi, manba yangiligi ko‘rsatkichi,
  takror manba deduplikatsiyasi va veb interfeys qo‘shish mumkin.
