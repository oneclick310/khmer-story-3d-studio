import base64
import json
import re
import uuid
from pathlib import Path
from typing import Any, Dict, List

import httpx

from khmer_utils import split_khmer_story_into_scenes

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOADS_DIR = BASE_DIR / "data" / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)


DEFAULT_CHARACTER_BIBLE = {
    "mother": {
        "name": "ម៉ែ (អ្នកស្រី សុខា)",
        "childhood": "Cambodian mother in her late 30s, dark hair in a neat low bun with soft strands, dark maroon long-sleeve buttoned blouse and traditional patterned sampot",
        "youth": "Cambodian mother in her late 40s, subtle laugh lines, same dark maroon blouse and sampot, tired yet loving eyes",
        "adult": "Older Cambodian mother in her late 50s with graceful silver streaks in her hair bun, warm proud smile, wearing traditional maroon silk blouse",
    },
    "son": {
        "name": "កូនប្រុស (ដារ៉ា)",
        "childhood": "10-year-old rural Cambodian boy with short tousled black hair, big brown eyes, worn mustard-yellow t-shirt and shorts",
        "youth": "16-year-old Cambodian teenage boy, taller, determined gaze, simple faded blue school shirt carrying books",
        "adult": "24-year-old grown Cambodian young man, neat black hair, crisp white collared shirt, warm confident smile returning home",
    },
    "father": {
        "name": "ពុក (លោក សំបូរ)",
        "childhood": "Cambodian father in his 40s, short hair, warm brown collared shirt with red-and-white checkered krama scarf around his neck",
        "youth": "Cambodian father in his late 40s, weathered kind face, krama scarf on shoulder",
        "adult": "Older Cambodian father in his 50s, gentle smile, neatly combed grey-flecked hair, light shirt with krama",
    },
}


DEMO_STORY_SHORT: Dict[str, Any] = {
    "id": "demo_kc_talk",
    "title": "បាយមួយចាន និងពាក្យសួររបស់ម៉ែ (គំរូ KC Talk)",
    "targetMinutes": 1,
    "watermark": "KC Talk",
    "aspectRatio": "9:16",
    "bgm": "/assets/audio/warm_village.mp3",
    "bgmVolume": 0.16,
    "scenes": [
        {
            "id": "scene_1",
            "title": "ឈុតទី ១៖ ផ្ទះបាយពេលព្រឹក",
            "narration": "ព្រឹកនោះ ម៉ែកំពុងដាំបបរនៅក្នុងផ្ទះបាយឈើតូចមួយ។ ផ្សែងបបរហុយឡើងតិចៗ ក្រោមពន្លឺថ្ងៃដែលចាំងកាត់បង្អួចឈើ។",
            "speaker": "អ្នកនិទាន (ស្រី)",
            "voice": "km-KH-SreymomNeural",
            "rate": "+0%",
            "pitch": "+0Hz",
            "visualSource": "image",
            "imageUrl": "/assets/scenes/scene_kitchen.jpg",
            "videoUrl": "",
            "motion": "zoom_in",
            "cameraPreset": "over_shoulder",
            "lighting": "morning_warm",
            "emotion": "gentle",
            "evolutionStage": "childhood",
            "evolutionLabel": "ដំណាក់កាលទី១៖ វ័យកុមារភាព (១០ ឆ្នាំ)",
            "aiPrompt": "Stylized 3D animated Cambodian kitchen, morning sunlight, mother in maroon blouse stirring steaming rice pot, warm wooden walls.",
            "audioUrl": "",
            "duration": 6.8,
            "timings": [],
        },
        {
            "id": "scene_2",
            "title": "ឈុតទី ២៖ សំណួររបស់ម៉ែ",
            "narration": "ម៉ែស្ងាត់មួយសន្ទុះ រួចសួរខ្ញុំថា «កូនចង់ឱ្យម៉ែបាត់បង់ពុកម្ដងទៀតឬ?»",
            "speaker": "ម៉ែ (ស្រីមុំ)",
            "voice": "km-KH-SreymomNeural",
            "rate": "-4%",
            "pitch": "-2Hz",
            "visualSource": "image",
            "imageUrl": "/assets/scenes/scene_mother.jpg",
            "videoUrl": "",
            "motion": "zoom_in",
            "cameraPreset": "mother_medium",
            "lighting": "morning_warm",
            "emotion": "worried",
            "evolutionStage": "childhood",
            "evolutionLabel": "ដំណាក់កាលទី១៖ វ័យកុមារភាព (១០ ឆ្នាំ)",
            "aiPrompt": "Stylized 3D medium close-up of Cambodian mother holding wooden spoon with tender worried expression in warm rustic kitchen.",
            "audioUrl": "",
            "duration": 5.2,
            "timings": [],
        },
        {
            "id": "scene_3",
            "title": "ឈុតទី ៣៖ ទឹកមុខកូនប្រុស",
            "narration": "ខ្ញុំឱនមុខចុះ មិនហ៊ានតបឡើយ។ ខ្ញុំដឹងថាម៉ែមិនចង់ជឿទេ តែម៉ែបានមើលថែគ្រួសារអស់បីថ្ងៃ ទាំងមិនដេក។",
            "speaker": "កូនប្រុស (ពិសិដ្ឋ)",
            "voice": "km-KH-PisethNeural",
            "rate": "-3%",
            "pitch": "+2Hz",
            "visualSource": "image",
            "imageUrl": "/assets/scenes/scene_boy.jpg",
            "videoUrl": "",
            "motion": "pan_right",
            "cameraPreset": "boy_closeup",
            "lighting": "morning_warm",
            "emotion": "sad",
            "evolutionStage": "childhood",
            "evolutionLabel": "ដំណាក់កាលទី១៖ វ័យកុមារភាព (១០ ឆ្នាំ)",
            "aiPrompt": "Stylized 3D emotional close-up of 10-year-old Cambodian boy in mustard yellow shirt looking down thoughtfully inside wooden house.",
            "audioUrl": "",
            "duration": 7.0,
            "timings": [],
        },
        {
            "id": "scene_4",
            "title": "ឈុតទី ៤៖ ពេលបាយល្ងាចក្រោមពន្លឺចង្កៀង",
            "narration": "ពេលយើងអង្គុយញ៉ាំបាយ ម៉ែសួរពុកដោយសំឡេងស្រទន់។ ក្រោមពន្លឺចង្កៀងប្រេងកាត ពុកញញឹម រួចនិយាយថា គ្រួសារយើងនឹងឆ្លងផុតរឿងលំបាកនេះទាំងអស់គ្នា។",
            "speaker": "អ្នកនិទាន (ស្រី)",
            "voice": "km-KH-SreymomNeural",
            "rate": "+0%",
            "pitch": "+0Hz",
            "visualSource": "image",
            "imageUrl": "/assets/scenes/scene_dinner.jpg",
            "videoUrl": "",
            "motion": "zoom_out",
            "cameraPreset": "dinner_table",
            "lighting": "evening_lamp",
            "emotion": "gentle",
            "evolutionStage": "youth",
            "evolutionLabel": "ដំណាក់កាលទី២៖ ការតស៊ូ និងក្ដីសង្ឃឹម",
            "aiPrompt": "Stylized 3D cozy evening rural Cambodian family dinner around low wooden table with kerosene lamp, father wearing krama scarf.",
            "audioUrl": "",
            "duration": 9.2,
            "timings": [],
        },
        {
            "id": "scene_5",
            "title": "ឈុតទី ៥៖ ការវិវត្តន៍ ១៤ ឆ្នាំក្រោយមក",
            "narration": "ដប់បួនឆ្នាំកន្លងផុតទៅ កុមារាតូចកាលនោះបានធំពេញវ័យ ហើយត្រឡប់មកផ្ទះវិញ។ សក់របស់ម៉ែមានស្កូវខ្លះហើយ តែស្នាមញញឹមក្រោមថ្ងៃរៀបលិច នៅតែកក់ក្ដៅដូចដើម។",
            "speaker": "អ្នកនិទាន (ស្រី)",
            "voice": "km-KH-SreymomNeural",
            "rate": "-2%",
            "pitch": "+0Hz",
            "visualSource": "image",
            "imageUrl": "/assets/scenes/scene_evolved.jpg",
            "videoUrl": "",
            "motion": "zoom_out",
            "cameraPreset": "evolved_sunset",
            "lighting": "sunset_gold",
            "emotion": "happy",
            "evolutionStage": "adult",
            "evolutionLabel": "ដំណាក់កាលទី៣៖ វ័យពេញវ័យ (២៤ ឆ្នាំ) & ការវិវត្តន៍រូបរាង",
            "aiPrompt": "Stylized 3D golden sunset reunion, grown 24-year-old Cambodian son in white shirt smiling with older greying mother by stilt house and rice fields.",
            "audioUrl": "",
            "duration": 9.8,
            "timings": [],
        },
    ],
}


LONG_STORY_CHAPTERS_KM = [
    (
        "ជំពូកទី១៖ ភូមិកំណើត និងផ្ទះបាយឈើតូច",
        [
            "កាលខ្ញុំមានអាយុដប់ឆ្នាំ គ្រួសារយើងរស់នៅក្នុងផ្ទះឈើតូចមួយ ជាប់នឹងវាលស្រែពណ៌បៃតងខ្ចី។ រៀងរាល់ព្រឹកព្រលឹម ផ្សែងភ្លើងចង្ក្រានដីរបស់ម៉ែ តែងហុយឡើងលើមេឃ មុនពេលសំឡេងមាន់រងាវស្ងាត់ទៅវិញ។",
            "ម៉ែពាក់អាវពណ៌ឈាមជ្រូកចាស់មួយ និងសំពត់ហូលធម្មតា បួងសក់យ៉ាងស្អាត រួចឈរកូរបបរសដោយក្ដីយកចិត្តទុកដាក់។ ទោះជីវភាពក្រីក្របន្តិចមែន តែផ្ទះតូចរបស់យើងតែងតែពោរពេញទៅដោយភាពកក់ក្ដៅ។",
            "ថ្ងៃមួយ ពុកបានទៅធ្វើការឆ្ងាយនៅឯព្រំដែន ហើយមិនទាន់ត្រឡប់មកវិញតាមថ្ងៃកំណត់ឡើយ។ ខ្ញុំឃើញម៉ែឈរមើលផ្លូវលំមុខផ្ទះរាល់ល្ងាច ដោយទឹកមុខព្រួយបារម្ភ ប៉ុន្តែម៉ែមិនដែលឱ្យខ្ញុំឃើញទឹកភ្នែកឡើយ។",
            "ព្រឹកនោះ ខ្ញុំដើរចូលទៅក្នុងផ្ទះបាយ រួចសួរម៉ែថា តើខ្ញុំអាចឈប់រៀន ដើម្បីទៅជួយរកពុក និងជួយធ្វើការរកលុយឱ្យម៉ែបានទេ?",
            "ម៉ែស្ងាត់មួយសន្ទុះ រួចបែរមកសួរខ្ញុំដោយសំឡេងញ័រតិចៗថា «កូនចង់ឱ្យម៉ែបាត់បង់ពុកម្ដងទៀតឬ? កូននៅតូចណាស់ ការងាររបស់កូនគឺត្រូវខំរៀនឱ្យចេះដឹង»។",
            "ខ្ញុំឱនមុខចុះ មិនហ៊ានមើលភ្នែកម៉ែឡើយ។ ខ្ញុំដឹងថាម៉ែមិនចង់ជឿពាក្យចចាមអារ៉ាមពីអ្នកភូមិទេ តែម៉ែបានរង់ចាំពុកអស់បីថ្ងៃ ទាំងមិនដេក មិនញ៉ាំបាយឆ្ងាញ់ឡើយ។",
            "ម៉ែដួសបបរក្ដៅៗដាក់ចាន រួចហុចឱ្យខ្ញុំទាំងដៃញ័រតិចៗ។ ខ្ញុំក៏សុំឱ្យម៉ែសួររឿងដែលម៉ែលាក់ទុកក្នុងចិត្ត ព្រោះមានតែពុកពិតដឹងថាគ្រួសារយើងធ្លាប់ឆ្លងកាត់អ្វីខ្លះ។",
            "ល្ងាចនោះ ព្យុះភ្លៀងធ្លាក់ខ្លាំង ផ្គរលាន់កក្រើកពេញភូមិ។ ស្រាប់តែមានសំឡេងគោះទ្វារឈើលាន់ឡើង ហើយមនុស្សដែលឈរទទឹកជោកនៅមុខផ្ទះ គឺពុកដែលមានក្រមាពណ៌ក្រហមឆ្លាស់សពាក់លើស្មា។",
        ],
    ),
    (
        "ជំពូកទី២៖ ពន្លឺចង្កៀងប្រេងកាត និងពាក្យសន្យា",
        [
            "ពេលយើងអង្គុយញ៉ាំបាយជុំគ្នានៅលើកន្ទេល ជុំវិញតុមូលឈើតូចមួយ ក្រោមពន្លឺចង្កៀងប្រេងកាតដ៏ស្រទន់ ម៉ែសួរពុកពីដំណើរដែលយឺតយ៉ាវ។ ពុកញញឹម រួចប្រាប់ថា ស្ពានខូចដោយសារទឹកជំនន់ ទើបពុកត្រូវដើរវាងផ្លូវព្រៃ។",
            "យប់នោះ បាយសមួយចាន និងត្រីអាំងមួយដុំ មានរសជាតិឆ្ងាញ់ជាងម្ហូបណាៗទាំងអស់។ ពុកដាក់ដៃលើស្មាខ្ញុំ រួចផ្ដាំថា «កូនប្រុស! ភាពក្រីក្រមិនមែនជាកំហុសទេ តែការបោះបង់ក្ដីសុបិន ទើបជារឿងគួរឱ្យស្ដាយ»។",
            "ពាក្យសម្ដីរបស់ពុកនៅក្រោមពន្លឺចង្កៀងយប់នោះ បានដក់ជាប់ក្នុងបេះដូងខ្ញុំជារៀងរហូត។ ចាប់ពីថ្ងៃនោះមក ខ្ញុំតែងក្រោកពីម៉ោងប្រាំព្រឹក ជួយម៉ែដងទឹក ដាំបាយ មុនពេលជិះកង់ចាស់ទៅសាលារៀន។",
            "ពេលវេលាចេះតែកន្លងផុតទៅ ប្រាំមួយឆ្នាំក្រោយមក ក្មេងប្រុសពាក់អាវពណ៌លឿងកាលនោះ បានក្លាយជាយុវជនអាយុដប់ប្រាំមួយឆ្នាំ ដែលមានរូបរាងខ្ពស់ស្រឡះ និងកែវភ្នែកពោរពេញដោយការតាំងចិត្ត។",
            "អាវសិស្សសាលាពណ៌សរបស់ខ្ញុំ ចាប់ផ្ដើមស្លេកពណ៌បន្តិច ប៉ុន្តែសៀវភៅមេរៀនរបស់ខ្ញុំ តែងតែស្អាត និងពេញដោយកំណត់ត្រា។ នៅផ្ទះ សក់របស់ម៉ែចាប់ផ្ដើមមានសរសៃស្កូវមួយៗ ហើយដៃរបស់ម៉ែកាន់តែគ្រើមដោយសារការងារស្រែចម្ការ។",
            "រាល់យប់ដែលខ្ញុំអង្គុយមើលមេរៀនដល់យប់ជ្រៅ ម៉ែតែងតែស្ងោរទឹកក្ដៅ និងដាក់ដំឡូងស្ងោរមួយចានក្បែរតុខ្ញុំជានិច្ច ដោយមិននិយាយអ្វីច្រើនឡើយ ក្រៅពីស្នាមញញឹមដ៏ទន់ភ្លន់។",
            "ពេលខ្ញុំប្រឡងជាប់អាហារូបករណ៍ទៅរៀននៅទីក្រុងភ្នំពេញ ម៉ែបានរៀបចំបង្វេចសម្លៀកបំពាក់ និងដាក់ក្រមាថ្មីមួយរបស់ពុកចូលក្នុងកាបូបខ្ញុំ។ ម៉ែប្រាប់ថា «ពេលណាកូននឹកផ្ទះ ឬហត់នឿយ សូមមើលក្រមានេះ ហើយនឹកដល់ពុកម៉ែ»។",
            "ការរស់នៅទីក្រុងមិនងាយស្រួលឡើយ។ ពេលថ្ងៃខ្ញុំទៅរៀននៅសាកលវិទ្យាល័យ ពេលល្ងាចខ្ញុំធ្វើការក្រៅម៉ោង ដើម្បីកុំឱ្យម៉ែនិងពុកត្រូវលំបាកផ្ញើលុយមកទៀត។",
        ],
    ),
    (
        "ជំពូកទី៣៖ ការវិវត្តន៍នៃជីវិត និងការត្រឡប់មកផ្ទះវិញ",
        [
            "ដប់បួនឆ្នាំបានកន្លងផុតទៅ តាំងពីព្រឹកដែលម៉ែឈរកូរបបរក្នុងផ្ទះបាយឈើនោះ។ កុមារាអាយុដប់ឆ្នាំកាលនោះ ឥឡូវបានវិវត្តន៍ខ្លួនក្លាយជាវិស្វករវ័យម្ភៃបួនឆ្នាំ ពាក់អាវសស្អាត និងមានទំនុកចិត្ត។",
            "ល្ងាចថ្ងៃអាទិត្យមួយ ក្រោមពន្លឺថ្ងៃរៀបលិចពណ៌មាសចាំងលើវាលស្រែ និងដើមត្នោតខ្មែរ ខ្ញុំបានត្រឡប់មកដល់ផ្ទះឈើនៅភូមិកំណើតវិញ ជាមួយនឹងដំណឹងល្អដ៏ធំបំផុតក្នុងជីវិត។",
            "ម៉ែដែលឥឡូវមានវ័យហាសិបប្រាំឆ្នាំ សក់ស្កូវច្រើនជាងមុន តែនៅតែពាក់អាវពណ៌ឈាមជ្រូកដដែល បានដើរចេញមកទទួលខ្ញុំនៅរានហាលផ្ទះឈើ ដោយទឹកភ្នែកនៃក្ដីរំភើប។",
            "ខ្ញុំចាប់ដៃដ៏កក់ក្ដៅរបស់ម៉ែ រួចនិយាយថា «ម៉ែ! កូនបានរក្សាពាក្យសន្យារបស់កូនហើយ។ ចាប់ពីថ្ងៃនេះទៅ ម៉ែនិងពុកមិនបាច់ហត់នឿយដូចមុនទៀតទេ»។",
            "ពុកដើរចេញមកពីខាងក្នុង ជាមួយនឹងស្នាមញញឹមមោទនភាព ក្រមាខ្មែរនៅតែពាក់លើស្មាដូចកាលពីម្ភៃឆ្នាំមុន។ យើងទាំងបីនាក់ឈរមើលវាលស្រែពណ៌បៃតង និងថ្ងៃលិចជាមួយគ្នា។",
            "ជីវិតមនុស្សយើងតែងតែមានការវិវត្តន៍ និងផ្លាស់ប្ដូរទៅតាមពេលវេលា ពីកុមារភាពដល់វ័យពេញវ័យ ពីភាពលំបាកដល់ភាពជោគជ័យ។ ប៉ុន្តែរឿងតែមួយគត់ដែលមិនដែលផ្លាស់ប្ដូរនោះ គឺក្ដីស្រឡាញ់ដ៏បរិសុទ្ធរបស់ឪពុកម្ដាយ។",
            "សូមអរគុណដែលបានតាមដានរឿងនិទាននេះតាំងពីដើមដល់ចប់។ ប្រសិនបើអ្នកពេញចិត្ត សូមកុំភ្លេចចុច Like និងចែករំលែកទៅកាន់មនុស្សជាទីស្រឡាញ់របស់អ្នកផង។ ជួបគ្នាថ្មីក្នុងរឿងនិទានក្រោយ!",
        ],
    ),
]


def build_long_story_template(target_minutes: int = 10) -> Dict[str, Any]:
    """Generate a rich multi-chapter Khmer story scaled toward 10-15 minutes."""
    all_lines: List[str] = []
    for _chapter, paras in LONG_STORY_CHAPTERS_KM:
        all_lines.extend(paras)

    # For 10-15 minute target (~65-95 scenes), create expanded reflective chapters if requested
    target_scenes = max(12, min(90, int(target_minutes * 5.5)))
    expanded = list(all_lines)
    if target_minutes >= 10 and len(expanded) < target_scenes:
        # Build additional cohesive reflective scenes across the 3 life stages
        extra_beats = [
            "នៅក្រោមដើមស្វាយមុខផ្ទះ ខ្ញុំតែងអង្គុយគូររូបផ្ទះថ្មីមួយនៅលើដីខ្សាច់ ដោយសង្ឃឹមថាថ្ងៃណាមួយ ខ្ញុំនឹងអាចសង់ផ្ទះដ៏រឹងមាំជូនម៉ែនិងពុក មិនឱ្យលិចទឹកពេលរដូវវស្សាមកដល់។",
            "ពេលភ្លៀងធ្លាក់ខ្លាំង ដំបូលស័ង្កសីចាស់តែងតែធ្លុះទឹកស្រក់ចុះមកលើក្ដារផ្ទះ។ ម៉ែតែងយកចានដែកមកត្រងទឹក រួចប្រញាប់គ្របភួយឱ្យខ្ញុំកុំឱ្យត្រជាក់ ទាំងខ្លួនម៉ែផ្ទាល់ទទឹកជោក។",
            "ព្រឹកឡើង ពុកតែងកាន់ចបកាប់ដើរទៅស្រែទាំងព្រលឹម ទឹកសន្សើមនៅជាប់លើចុងស្មៅនៅឡើយ។ ញើសដែលហូរចុះតាមថ្ពាល់របស់ពុក គឺជាតម្លៃនៃសៀវភៅ និងប៊ិកដែលខ្ញុំប្រើរាល់ថ្ងៃ។",
            "នៅសាលារៀន ពេលមិត្តភក្ដិខ្លះមានកង់ថ្មី និងកាបូបស្អាត ខ្ញុំធ្លាប់មានអារម្មណ៍តូចចិត្តម្ដងម្កាល។ ប៉ុន្តែរាល់ពេលនឹកឃើញដៃម៉ែដែលកូរបបរទាំងព្រលឹម ខ្ញុំក៏ប្រែភាពតូចចិត្តនោះទៅជាកម្លាំងចិត្តវិញ។",
            "គ្រូបង្រៀនរបស់ខ្ញុំធ្លាប់សរសើរថា ភាពឧស្សាហ៍ព្យាយាមរបស់ខ្ញុំ នឹងនាំខ្ញុំទៅកាន់អនាគតដ៏ភ្លឺស្វាង។ ថ្ងៃនោះ ខ្ញុំរត់ត្រឡប់មកផ្ទះយ៉ាងលឿន ដើម្បីបង្ហាញបណ្ណសរសើរដំបូងជូនម៉ែ។",
            "ម៉ែកាន់បណ្ណសរសើរនោះដោយដៃទាំងពីរ មើលហើយមើលទៀត រួចយកទៅបិទនៅលើជញ្ជាំងឈើក្បែរតុបាយ។ នោះជាគ្រឿងតុបតែងដ៏មានតម្លៃបំផុតនៅក្នុងផ្ទះតូចរបស់យើង។",
            "ពេលខ្ញុំឈានចូលវ័យយុវវ័យ រូបរាងខ្ញុំផ្លាស់ប្ដូរច្រើន សំឡេងចាប់ផ្ដើមគ្រលរ ហើយក្ដីសុបិនក៏កាន់តែធំឡើង។ ខ្ញុំចាប់ផ្ដើមបង្រៀនគួរក្មេងៗក្នុងភូមិនៅថ្ងៃចុងសប្ដាហ៍ ដើម្បីរកប្រាក់ជួយទិញថ្នាំឱ្យម៉ែ។",
            "នៅទីក្រុងភ្នំពេញ យប់ខ្លះខ្ញុំហត់នឿយស្ទើរតែដួល ប៉ុន្តែសំឡេងទូរស័ព្ទរបស់ម៉ែដែលសួរថា «កូនញ៉ាំបាយហើយឬនៅ?» តែងតែជាឱសថដ៏ស័ក្ដិសិទ្ធិជួយឱ្យខ្ញុំក្រោកឈរឡើងវិញ។",
            "ថ្ងៃទទួលសញ្ញាបត្របរិញ្ញាបត្រ ម៉ែនិងពុកបានធ្វើដំណើរពីស្រុកស្រែមកទីក្រុងជាលើកដំបូង។ ពេលខ្ញុំពាក់មួកបញ្ចប់ការសិក្សាជូនម៉ែ ស្នាមញញឹមរបស់ម៉ែបានលុបបំបាត់ភាពនឿយហត់ទាំងអស់ក្នុងរយៈពេលម្ភៃឆ្នាំ។",
            "នៅទីបំផុត ការតស៊ូដោយភាពស្មោះត្រង់ និងកតញ្ញូតាធម៌ មិនដែលធ្វើឱ្យអ្នកណាម្នាក់ខកបំណងឡើយ។ គ្រប់ជំហាននៃការវិវត្តន៍ជីវិត សុទ្ធតែមានមេរៀនដ៏មានតម្លៃ។",
        ]
        # Interleave extra beats naturally before the finale
        head = expanded[:-3]
        tail = expanded[-3:]
        while len(head) + len(tail) < min(target_scenes, 48):
            head.extend(extra_beats)
        expanded = head[: max(len(expanded) - 3, target_scenes - 3)] + tail

    full_script = "\n".join(expanded)
    scenes = split_khmer_story_into_scenes(full_script, target_minutes=target_minutes)
    return {
        "id": f"long_story_{target_minutes}m",
        "title": f"បាយមួយចាន និងការវិវត្តន៍នៃជីវិត (គម្រោងវីដេអូ {target_minutes} នាទី)",
        "targetMinutes": target_minutes,
        "watermark": "KC Talk",
        "aspectRatio": "16:9" if target_minutes >= 10 else "9:16",
        "bgm": "/assets/audio/emotional_memory.mp3",
        "bgmVolume": 0.14,
        "scenes": scenes,
    }


async def generate_khmer_story_with_gemini(
    api_key: str,
    topic: str,
    target_minutes: int = 10,
    style: str = "រឿងនិទានគ្រួសារជនបទខ្មែរ 3D បែប KC Talk",
    aspect_ratio: str = "9:16",
) -> Dict[str, Any]:
    """Use user's Gemini API key to generate a multi-scene Khmer story with character evolution."""
    if not api_key or not api_key.strip():
        raise ValueError("សូមបញ្ចូល Gemini API Key ជាមុនសិន ដើម្បីប្រើមុខងារបង្កើតសាច់រឿងដោយ AI។")

    scene_count = max(6, min(75, int(target_minutes * 5)))
    prompt = f"""You are a master Cambodian (Khmer) 3D animated storytelling director creating a video in the style of popular Khmer 3D family drama/life-lesson storytelling (like KC Talk).

Topic: {topic}
Style: {style}
Target video length: {target_minutes} minutes (generate {scene_count} distinct cinematic scenes).
CRITICAL REQUIREMENTS:
1. Write natural, deeply emotional, grammatically correct Cambodian Khmer narration for each scene (2-3 rich sentences per scene so total duration reaches ~{target_minutes} minutes).
2. Show clear CHARACTER APPEARANCE EVOLUTION (ការវិវត្តន៍រូបរាង) across 3 stages:
   - Stage 1 ("childhood"): early life / starting appearance
   - Stage 2 ("youth"): growing / struggle / mid evolution
   - Stage 3 ("adult"): mature / evolved appearance & clothing / resolution
3. For each scene, provide an English 3D Pixar/Blender-style image generation prompt (`aiPrompt`) keeping character appearance consistent while evolving across stages.

Return STRICT JSON ONLY (no markdown fences) with this exact structure:
{{
  "title": "ចំណងជើងរឿងជាភាសាខ្មែរ",
  "characterBible": "Detailed English consistency description of main characters and how they evolve across stages",
  "scenes": [
    {{
      "title": "ឈុតទី ១៖ ...",
      "narration": "អត្ថបទនិទានភាសាខ្មែរ...",
      "voice": "km-KH-SreymomNeural or km-KH-PisethNeural",
      "cameraPreset": "over_shoulder | mother_medium | boy_closeup | dinner_table | evolved_sunset",
      "lighting": "morning_warm | evening_lamp | sunset_gold",
      "emotion": "gentle | worried | sad | happy",
      "evolutionStage": "childhood | youth | adult",
      "evolutionLabel": "ដំណាក់កាលជាភាសាខ្មែរ",
      "motion": "zoom_in | zoom_out | pan_left | pan_right",
      "aiPrompt": "Stylized 3D animation film still..."
    }}
  ]
}}"""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key.strip()}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.85,
            "responseMimeType": "application/json",
        },
    }

    async with httpx.AsyncClient(timeout=90.0) as client:
        resp = await client.post(url, json=payload)
        if resp.status_code != 200:
            raise RuntimeError(f"Gemini API error ({resp.status_code}): {resp.text[:300]}")
        data = resp.json()

    text = data["candidates"][0]["content"]["parts"][0]["text"]
    cleaned = re.sub(r"^```json\s*|\s*```$", "", text.strip())
    parsed = json.loads(cleaned)

    demo_imgs = [
        "/assets/scenes/scene_kitchen.jpg",
        "/assets/scenes/scene_mother.jpg",
        "/assets/scenes/scene_boy.jpg",
        "/assets/scenes/scene_dinner.jpg",
        "/assets/scenes/scene_evolved.jpg",
    ]

    normalized_scenes = []
    for idx, sc in enumerate(parsed.get("scenes", [])):
        evo = sc.get("evolutionStage", "childhood")
        fallback_img = demo_imgs[4] if evo == "adult" else demo_imgs[idx % 4]
        normalized_scenes.append(
            {
                "id": f"scene_{idx + 1}",
                "title": sc.get("title") or f"ឈុតទី {idx + 1}",
                "narration": sc.get("narration") or "",
                "speaker": "សំឡេងប្រុស (ពិសិដ្ឋ)"
                if sc.get("voice") == "km-KH-PisethNeural"
                else "សំឡេងស្រី (ស្រីមុំ)",
                "voice": sc.get("voice")
                if sc.get("voice") in ("km-KH-SreymomNeural", "km-KH-PisethNeural")
                else "km-KH-SreymomNeural",
                "rate": "+0%",
                "pitch": "+0Hz",
                "visualSource": "image",
                "imageUrl": fallback_img,
                "videoUrl": "",
                "motion": sc.get("motion", "zoom_in"),
                "cameraPreset": sc.get("cameraPreset", "over_shoulder"),
                "lighting": sc.get("lighting", "morning_warm"),
                "emotion": sc.get("emotion", "gentle"),
                "evolutionStage": evo,
                "evolutionLabel": sc.get("evolutionLabel") or "ការវិវត្តន៍តាមសាច់រឿង",
                "aiPrompt": sc.get("aiPrompt") or "",
                "audioUrl": "",
                "duration": max(4.5, round(len(sc.get("narration", "")) / 14.5, 2)),
                "timings": [],
            }
        )

    return {
        "title": parsed.get("title") or topic,
        "characterBible": parsed.get("characterBible") or "",
        "aspectRatio": aspect_ratio,
        "targetMinutes": target_minutes,
        "scenes": normalized_scenes,
    }


async def generate_scene_image_with_ai(
    api_key: str,
    prompt: str,
    character_bible: str = "",
    evolution_stage: str = "childhood",
    aspect_ratio: str = "9:16",
) -> str:
    """Generate a 3D animated scene image using Gemini / Imagen API and return its local URL."""
    if not api_key or not api_key.strip():
        raise ValueError("សូមបញ្ចូល Gemini API Key នៅក្នុងការកំណត់ AI ជាមុនសិន។")

    full_prompt = (
        f"Stylized 3D animated Cambodian cinema storytelling still (Pixar/Blender aesthetic), "
        f"warm lighting, expressive characters, NO text, NO subtitles, NO watermark. "
        f"Evolution stage: {evolution_stage}. "
        f"{('Character consistency: ' + character_bible + '. ') if character_bible else ''}"
        f"Scene: {prompt}"
    )

    key = api_key.strip()
    img_bytes = None
    ext = "png"

    async with httpx.AsyncClient(timeout=90.0) as client:
        # 1) Try Imagen 3 / Imagen 4 predict endpoint first
        for model_name in ("imagen-3.0-generate-002", "imagen-4.0-generate-001"):
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:predict?key={key}"
                payload = {
                    "instances": [{"prompt": full_prompt}],
                    "parameters": {
                        "sampleCount": 1,
                        "aspectRatio": "9:16" if aspect_ratio == "9:16" else "16:9",
                    },
                }
                r = await client.post(url, json=payload)
                if r.status_code == 200:
                    preds = r.json().get("predictions") or []
                    if preds and preds[0].get("bytesBase64Encoded"):
                        img_bytes = base64.b64decode(preds[0]["bytesBase64Encoded"])
                        ext = "png"
                        break
            except Exception:
                continue

        # 2) Fallback to Gemini multimodal image generation model
        if img_bytes is None:
            for model_name in ("gemini-2.5-flash-image-preview", "gemini-2.0-flash-exp-image-generation"):
                try:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={key}"
                    payload = {
                        "contents": [{"parts": [{"text": full_prompt}]}],
                        "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]},
                    }
                    r = await client.post(url, json=payload)
                    if r.status_code == 200:
                        parts = r.json()["candidates"][0]["content"]["parts"]
                        for p in parts:
                            inline = p.get("inlineData") or p.get("inline_data")
                            if inline and inline.get("data"):
                                img_bytes = base64.b64decode(inline["data"])
                                mime = inline.get("mimeType") or inline.get("mime_type") or "image/png"
                                ext = "jpg" if "jpeg" in mime else "png"
                                break
                    if img_bytes:
                        break
                except Exception:
                    continue

    if not img_bytes:
        raise RuntimeError(
            "មិនអាចបង្កើតរូបភាពពី Gemini/Imagen API បានទេ។ សូមពិនិត្យមើល API Key ឬ quota របស់អ្នក។"
        )

    filename = f"ai_scene_{uuid.uuid4().hex[:12]}.{ext}"
    out_path = UPLOADS_DIR / filename
    out_path.write_bytes(img_bytes)
    return f"/data/uploads/{filename}"
