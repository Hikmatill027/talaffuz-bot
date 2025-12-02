import asyncio
import logging
import os
import hashlib
from pathlib import Path
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import CommandStart
from aiogram.types import Message, FSInputFile, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

from gtts import gTTS

# Load environment variables
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")

# Directory structure
BASE_DIR = Path(__file__).parent
AUDIO_DIR = BASE_DIR / "audio_files"

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


# States
class UserState(StatesGroup):
    choosing_language = State()
    ready = State()


# Initialize bot and dispatcher
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode='HTML'))
storage = MemoryStorage()
dp = Dispatcher(storage=storage)
router = Router()


# ============================================
# UTILITY FUNCTIONS
# ============================================

def ensure_directories():
    """Create audio directory"""
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)


def get_safe_filename(text: str, language: str) -> str:
    """Generate safe filename using hash"""
    hash_object = hashlib.md5(f"{language}_{text}".encode())
    return hash_object.hexdigest()


# ============================================
# KEYBOARDS
# ============================================

def get_language_keyboard():
    """Language selection keyboard"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🇰🇷 Koreys tili")],
            [KeyboardButton(text="🇺🇸 Ingliz tili")]
        ],
        resize_keyboard=True
    )
    return keyboard


def get_change_language_keyboard():
    """Change language keyboard"""
    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔄 Tilni o'zgartirish")]
        ],
        resize_keyboard=True
    )
    return keyboard


# ============================================
# HANDLERS
# ============================================

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    """Start command"""
    welcome_text = (
        "Assalomu alaykum! 👋\n\n"
        "Men talaffuz botiman. Sizga ingliz va koreys tillarida "
        "so'z va iboralarning to'g'ri talaffuzini audio shaklida beraman.\n\n"
        "Tilni tanlang:"
    )

    await message.answer(welcome_text, reply_markup=get_language_keyboard())
    await state.set_state(UserState.choosing_language)


@router.message(UserState.choosing_language, F.text.in_(["🇰🇷 Koreys tili", "🇺🇸 Ingliz tili"]))
async def select_language(message: Message, state: FSMContext):
    """Language selection"""
    if "Koreys" in message.text:
        language = "ko"
        language_name = "Koreys tili 🇰🇷"
    else:
        language = "en"
        language_name = "Ingliz tili 🇺🇸"

    await state.update_data(language=language)

    instruction_text = (
        f"✅ {language_name} tanlandi!\n\n"
        f"Endi so'z, ibora yoki idiomani yozing, "
        f"men sizga talaffuzni audio shaklida yuboraman 🔊"
    )

    await message.answer(instruction_text, reply_markup=get_change_language_keyboard())
    await state.set_state(UserState.ready)


@router.message(UserState.ready, F.text == "🔄 Tilni o'zgartirish")
async def change_language(message: Message, state: FSMContext):
    """Change language"""
    await message.answer("Tilni tanlang:", reply_markup=get_language_keyboard())
    await state.set_state(UserState.choosing_language)


@router.message(UserState.ready, F.text)
async def send_pronunciation(message: Message, state: FSMContext):
    """Send pronunciation audio"""
    user_data = await state.get_data()
    language = user_data.get('language', 'en')
    text = message.text.strip()

    # Show upload action
    await bot.send_chat_action(chat_id=message.chat.id, action='upload_voice')

    # Generate filename
    safe_name = message.text.strip()
    file_name = f"{safe_name}.mp3"
    file_path = AUDIO_DIR / file_name

    # Check cache
    if file_path.exists():
        logger.info(f"Keshdan: '{text}' ({language})")
        audio_file = FSInputFile(file_path)
        await message.answer_audio(audio_file, caption=f"🔊 <b>{text}</b>")
        return

    # Generate audio
    try:
        logger.info(f"Yaratilmoqda: '{text}' ({language})")
        tts = gTTS(text=text, lang=language)
        tts.save(str(file_path))

        audio_file = FSInputFile(file_path)
        await message.answer_audio(audio_file, caption=f"🔊 <b>{text}</b>")
        logger.info(f"Saqlandi: {file_path}")

    except Exception as e:
        logger.error(f"Xatolik: {e}")
        await message.reply(
            "❌ Kechirasiz, talaffuz yaratib bo'lmadi.\n"
            "Boshqa so'z yoki ibora yuboring."
        )


@router.message()
async def handle_other(message: Message, state: FSMContext):
    """Handle other messages"""
    current_state = await state.get_state()

    if current_state is None:
        await cmd_start(message, state)


# ============================================
# MAIN
# ============================================

async def on_startup():
    """Startup"""
    ensure_directories()
    logger.info("Bot ishga tushdi")


async def main():
    """Main function"""
    dp.include_router(router)
    await on_startup()

    logger.info("Polling boshlandi...")
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
