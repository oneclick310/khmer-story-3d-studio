# KhmerStory 3D Studio — ស្ទូឌីយោផលិតវីដេអូរឿងនិទាន 3D ភាសាខ្មែរ

វេបសាយផលិតវីដេអូនិទានរឿង 3D ភាសាខ្មែរ (ស្ទាយ៍ `KC Talk`) ដែលគាំទ្រការផលិតវីដេអូរយៈពេល **១០–១៥ នាទី** មានសំឡេងនិយាយខ្មែរធម្មជាតិ ការវិវត្តន៍រូបរាងតួអង្គ និងអក្សរខ្មែររត់ពណ៌លឿងពីក្រោម (Word-by-Word Karaoke Subtitles)។

## មុខងារសំខាន់ៗ
- **Hybrid 3D Visual Engine**:
  - រូបភាព 3D / AI + ចលនា Ken Burns (Zoom In / Zoom Out / Pan Left / Pan Right)
  - ម៉ាស៊ីន 3D ផ្ទាល់ក្នុង Browser (**Three.js**) មានផ្ទះឈើខ្មែរ តុបាយចង្កៀង និងតួអង្គ 3D វិវត្តន៍រូបរាង ៣ ដំណាក់កាល (`វ័យកុមារភាព` → `វ័យលូតលាស់` → `វ័យពេញវ័យ`)
  - Upload រូបភាព (`JPG/PNG`) ឬវីដេអូ (`MP4/WebM`) ផ្ទាល់ខ្លួន
  - បង្កើតសាច់រឿង និងរូបភាព 3D ដោយ **Gemini / Imagen API Key**
- **សំឡេងនិយាយភាសាខ្មែរឥតគិតថ្លៃ (Edge Neural TTS)**: `km-KH-SreymomNeural` (ស្រីមុំ) និង `km-KH-PisethNeural` (ពិសិដ្ឋ)
- **អក្សរខ្មែររត់ពណ៌លឿង (Karaoke ASS)**: បំបែកពាក្យខ្មែរដោយ ICU `Intl.Segmenter('km')` + Render តាម FFmpeg `libass` ជាមួយពុម្ពអក្សរ `Noto Sans Khmer Bold`
- **ទម្រង់ 9:16 (TikTok/Reels) & 16:9 (YouTube 10–15 នាទី)**: Export ជាឯកសារ **MP4 (720p / 1080p)** រួមជាមួយភ្លេង BGM និង Watermark

## របៀបដំណើរការលើម៉ាស៊ីនផ្ទាល់ (Local Setup)

### តម្រូវការប្រព័ន្ធ
- Python 3.10+
- Node.js 20+ (សម្រាប់ ICU Khmer Word Segmentation & Three.js)
- FFmpeg (`libass` + `fonts-noto-core` / `Noto Sans Khmer`)

### ដំឡើង និងដំណើរការ
```bash
pip install -r requirements.txt
npm install
python3 -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
```
បន្ទាប់មកបើក `http://localhost:8000` នៅក្នុង Browser។

## ដំណើរការដោយ Docker / Deploy ឡើង Cloud (Render, Railway, Cloud Run)
```bash
docker build -t khmer-story-3d-studio .
docker run -p 8000:8000 khmer-story-3d-studio
```
