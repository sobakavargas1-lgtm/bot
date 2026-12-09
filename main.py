import time
import telebot
from datetime import datetime

TOKEN = '9054837590:AAGXgFQfoVd5jMAlGj5FIIYN3U7JJTpb6wg'
ALLOWED_USERS = ['alinkin_ns', 'KittzyKatz']

bot = telebot.TeleBot(TOKEN)
user_data = {}

def parse_date(date_str):
    for fmt in ('%d.%m.%y', '%d.%m.%Y', '%d.%m'):
        try:
            dt = datetime.strptime(date_str, fmt)
            if fmt == '%d.%m':
                dt = dt.replace(year=datetime.now().year)
            return dt
        except ValueError:
            continue
    return None

@bot.message_handler(commands=['start'])
def start(message):
    if message.from_user.username not in ALLOWED_USERS:
        bot.send_message(message.chat.id, "Извините, у вас нет доступа к этому боту.")
        return
    msg = bot.send_message(message.chat.id, "Привет! Введи дату (например, 03.11 или 03.11.26):")
    bot.register_next_step_handler(msg, process_date_step)

def process_date_step(message):
    date_str = message.text.strip()
    date_obj = parse_date(date_str)
    if not date_obj:
        msg = bot.send_message(message.chat.id, "Не понял дату. Напиши, пожалуйста, в формате 03.11.26:")
        bot.register_next_step_handler(msg, process_date_step)
        return

    user_data[message.chat.id] = {'date_str': date_str, 'is_weekend': date_obj.weekday() >= 5}
    msg = bot.send_message(message.chat.id, "Сколько человек? (напиши просто цифру, например: 2)")
    bot.register_next_step_handler(msg, process_people_step)

def process_people_step(message):
    try:
        user_data[message.chat.id]['people'] = int(message.text.strip())
        msg = bot.send_message(message.chat.id, "Сколько часов? (напиши цифру: 1, 1.5, 2 или 2.5)")
        bot.register_next_step_handler(msg, process_hours_step)
    except ValueError:
        msg = bot.send_message(message.chat.id, "Нужна именно цифра (например: 2):")
        bot.register_next_step_handler(msg, process_people_step)

def process_hours_step(message):
    try:
        user_data[message.chat.id]['hours'] = float(message.text.replace(',', '.').strip())
        markup = telebot.types.ReplyKeyboardMarkup(one_time_keyboard=True, resize_keyboard=True)
        markup.add("В группе", "Индивидуально")
        msg = bot.send_message(message.chat.id, "Какой формат?", reply_markup=markup)
        bot.register_next_step_handler(msg, process_type_step)
    except ValueError:
        msg = bot.send_message(message.chat.id, "Напиши цифрой (например: 1.5):")
        bot.register_next_step_handler(msg, process_hours_step)

def process_type_step(message):
    user_data[message.chat.id]['is_indiv'] = (message.text == "Индивидуально")
    msg = bot.send_message(message.chat.id, "Напиши диапазон времени (например: с 17 до 19):", reply_markup=telebot.types.ReplyKeyboardRemove())
    bot.register_next_step_handler(msg, process_time_step)

def process_time_step(message):
    data = user_data.get(message.chat.id, {})
    if not data:
        bot.send_message(message.chat.id, "Произошла ошибка, нажми /start заново.")
        return

    hours = data['hours']
    people = data['people']
    is_weekend = data['is_weekend']
    is_indiv = data['is_indiv']
    time_str = message.text

    day_type = 'WE' if is_weekend else 'W'
    base_prices = {
        1.0: {'W': 2900, 'WE': 3250},
        1.5: {'W': 4300, 'WE': 4650},
        2.0: {'W': 5800, 'WE': 6000},
        2.5: {'W': 6500, 'WE': 6900}
    }

    try:
        total_price = base_prices[hours][day_type] * people
    except KeyError:
        bot.send_message(message.chat.id, "Указано нестандартное время. Нажми /start и выбери 1, 1.5, 2 или 2.5 часа.")
        return

    if is_indiv:
        total_price += 700 * hours * people

    if is_weekend:
        on_site_rate = 2800 if is_indiv else 2300
    else:
        on_site_rate = 2300 if is_indiv else 1800

    total_on_site = on_site_rate * hours * people
    prepay = total_price - total_on_site

    format_str = "индивидуально" if is_indiv else "в группе"
    hours_str_num = str(hours).replace('.0', '').replace('.', ',')

    if hours == 1.0:
        hours_word = "час"
    else:
        hours_word = "часа"

    if 11 <= people % 100 <= 19:
        people_word = "человек"
    elif people % 10 == 1:
        people_word = "человек"
    elif 2 <= people % 10 <= 4:
        people_word = "человека"
    else:
        people_word = "человек"

    final_text = f"{data['date_str']} {people} {people_word} {hours_str_num} {hours_word} {format_str}\n" \
                 f"Диапазон времени: {time_str}\n\n" \
                 f"По стоимости будет {int(total_price)}₽ за всё\n" \
                 f"Предоплата для брони точного окошка будет {int(prepay)}₽ за вами, остальная сумма на месте\n\n" \
                 f"Сейчас старший инструктор распределяет лошадок, инструкторов и группы, поэтому в ближайшее время я напишу вам точное время.\n" \
                 f"Дата и диапазон которое вы написали точно за вами закрепляется. Точное время чуть позднее будет.\n\n" \
                 f"СБЕРБАНК Стефания +79645669693\n" \
                 f"Как переведете пришлите пожалуйста скрин. Если сомневаетесь в безопасности платежа пожалуйста смотрите отзывы, и фотографии, у нас их много! ☺️ или могу прислать чеки других людей которые у нас уже были\n\n" \
                 f"По всем вопросам сюда и также по номеру сверху"

    bot.send_message(message.chat.id, final_text)
    bot.send_message(message.chat.id, "Готово! Нажми /start для нового расчета.")

bot.remove_webhook()
time.sleep(1)
while True:
    try:
        bot.infinity_polling(timeout=20, long_polling_timeout=10)
    except Exception:
        time.sleep(3)
