import sys
import subprocess

def install_and_import(package):
    try:
        __import__(package)
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", package])

install_and_import('telebot')
install_and_import('PIL')

import os
import shutil
import telebot
from telebot import types
from PIL import Image

TOKEN = "ВАШ_ТОКЕН"
bot = telebot.TeleBot(TOKEN)

STORY_WIDTH = 1080
STORY_HEIGHT = 1920

PREVIEW_WIDTH = 1080
PREVIEW_HEIGHT = 1440 

GAP_X = 0
GAP_Y = 20

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    bot.reply_to(message, "Пришли мне фото для нарезки сетки.")

@bot.message_handler(content_types=['photo'])
def handle_photo(message):
    photo_id = message.photo[-1].file_id
    file_info = bot.get_file(photo_id)
    
    user_dir = f"temp_{message.from_user.id}"
    os.makedirs(user_dir, exist_ok=True)
    photo_path = os.path.join(user_dir, "source.jpg")
    
    downloaded_file = bot.download_file(file_info.file_path)
    with open(photo_path, 'wb') as new_file:
        new_file.write(downloaded_file)
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton(text="6 частей (3х2)", callback_data="rows_2"))
    markup.add(types.InlineKeyboardButton(text="9 частей (3х3)", callback_data="rows_3"))
    markup.add(types.InlineKeyboardButton(text="12 частей (3х4)", callback_data="rows_4"))
    
    bot.send_message(message.chat.id, "Выберите сетку:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('rows_'))
def callback_inline(call):
    bot.answer_callback_query(call.id)
    rows = int(call.data.split('_')[1])
    columns = 3 
    
    user_dir = f"temp_{call.from_user.id}"
    photo_path = os.path.join(user_dir, "source.jpg")
    
    bot.edit_message_text(chat_id=call.message.chat.id, message_id=call.message.message_id, text="Обработка...")
    
    try:
        img = Image.open(photo_path)
        img_resized = img.resize((PREVIEW_WIDTH * columns, PREVIEW_HEIGHT * rows), Image.Resampling.LANCZOS)
        
        output_folder = os.path.join(user_dir, "output")
        os.makedirs(output_folder, exist_ok=True)
        
        for row in range(rows):
            for col in range(columns):
                left = col * PREVIEW_WIDTH - (col * GAP_X)
                upper = row * PREVIEW_HEIGHT - (row * GAP_Y)
                right = left + PREVIEW_WIDTH + (GAP_X if col < columns - 1 else 0)
                lower = upper + PREVIEW_HEIGHT + (GAP_Y if row < rows - 1 else 0)
                
                piece = img_resized.crop((left, upper, right, lower))
                piece = piece.resize((PREVIEW_WIDTH, PREVIEW_HEIGHT), Image.Resampling.LANCZOS)
                
                story = Image.new("RGB", (STORY_WIDTH, STORY_HEIGHT), (0, 0, 0))
                story.paste(piece, (0, (STORY_HEIGHT - PREVIEW_HEIGHT) // 2))
                
                story.save(os.path.join(output_folder, f"story_{row+1}_{col+1}.jpg"), "JPEG", quality=95)
        
        archive_path = os.path.join(user_dir, "stories_wall")
        shutil.make_archive(archive_path, 'zip', output_folder)
        
        with open(f"{archive_path}.zip", 'rb') as f:
            bot.send_document(call.message.chat.id, f, caption="Готово!")
            
    finally:
        if os.path.exists(user_dir): shutil.rmtree(user_dir)

if __name__ == "__main__":
    bot.infinity_polling()
