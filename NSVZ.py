# -*- coding: utf-8 -*-

import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F, Router
from aiogram.filters import CommandStart, Command
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import FSInputFile
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.client.default import DefaultBotProperties
from stats import register_user, setup_scheduler, get_stats_text
from details_data import DETAIL_TEXTS, DETAIL_BACK_MENU
import re
import os

# Словарь с путями к видеофайлам
VIDEO_IDS = {
    # 👤 Прием на работу
    "employment_contract_types": "BAACAgIAAxkBAANoaJnSi5_np3JeaTiRlvfUgFim1mwAAnBtAALJjvFK8b76JJcbAzk2BA",
    "employment_procedure": "BAACAgIAAxkBAANoaJnSi5_np3JeaTiRlvfUgFim1mwAAnBtAALJjvFK8b76JJcbAzk2BA",
    "job_instructions": "BAACAgIAAxkBAANoaJnSi5_np3JeaTiRlvfUgFim1mwAAnBtAALJjvFK8b76JJcbAzk2BA",
     "contract_term": "BAACAgIAAxkBAANoaJnSi5_np3JeaTiRlvfUgFim1mwAAnBtAALJjvFK8b76JJcbAzk2BA",
     "collective_agreement":"BAACAgIAAxkBAANoaJnSi5_np3JeaTiRlvfUgFim1mwAAnBtAALJjvFK8b76JJcbAzk2BA",

    "work_time_regime": "",
    "break_time":  "",
    "holiday_work":  "",
    "overtime":  "",
    "vacations":  "",
    "disciplinary_actions":  "",
    "medical_checkup_day":  "",

    # 💰 Оплата труда
    "salary_conditions": "",
    "tariff_grades": "",
    "pay_slip": "",
    "salary_taxes": "",
    "salary_payment_terms": "",
    "vacation_compensation": "",
    "guarantees_compensations": "",

    # 📋 Работа по совместительству
    "part_time_definition": "",
    "internal_external": "",
    "part_time_conditions": "",
    "part_time_contract": "",
    "part_time_hours": "",
    "part_time_salary": "",
    "part_time_vacation": "",
    "part_time_dismissal": "",

    # 🚪 Увольнение
    "dismissal_types": "",
    "mutual_dismissal": "",
    "dismissal_grounds": "",
    "dismissal_procedure": "",
    "young_specialist_dismissal": "",
    "dismissal_payments": "",

    # 🎓 Распределение
    "redistribution": "",
    "childcare_leave": "",
    "partial_employment": "",
    "distribution_period": "",
    "preliminary_tests": "",
    "young_specialist_vacation": "",
    "employer_info": "",

    # 🎓 Распределение - подвопросы
    "redistribution_spouse": "",
    "redistribution_production":"",
    "redistribution_liquidation":"",
    "redistribution_compensation":"",

    "distribution_period_info":"",
    "distribution_early_start":"",

    # 📊 Трудовой стаж
    "work_experience": "",

    # 🏥 Расчет больничного
    "sick_leave": "",

    # 🤝 Общественные организации
    "unions": ""
}



class OnlineReception(StatesGroup):
    consent = State()
    fio = State()
    placeWork = State()
    position = State()
    phone = State()
    time = State()

PHONE_REGEX = re.compile(r"^\+375\d{9}$")
MAX_LENGTH = 4000

def get_consent_kb():
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Согласен", callback_data="consent_yes")],
        [InlineKeyboardButton(text="❌ Не согласен", callback_data="consent_no")]
    ])
    return kb

def get_contact_kb():
    return types.ReplyKeyboardMarkup(keyboard=[
        [types.KeyboardButton(text="📱 Отправить контакт", request_contact=True)],
        [types.KeyboardButton(text="Отмена")]
    ], resize_keyboard=True, one_time_keyboard=True)

# Настройка логирования
logging.basicConfig(level=logging.INFO)

# Токен бота
default_properties = DefaultBotProperties(protect_content=True)
BOT_TOKEN = "8424760514:AAHE7AVv3oNK9YU2Y5qIJpZSdIS3szrUnwE"
ADMIN_CHAT_ID = -1002812233819  # ID группы

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN, default=default_properties)
dp = Dispatcher()

# --- Онлайн-приемная ---
PHONE_REGEX = re.compile(r"^\+375\d{9}$")  # Формат +375XXXXXXXXX

@dp.callback_query(F.data == "online_reception")
async def online_reception_start(callback: types.CallbackQuery, state: FSMContext):
    await callback.message.edit_text(
        "📞 <b>Онлайн-приемная</b>\n\n"
        "Чтобы мы могли связаться с вами, подтвердите согласие на обработку персональных данных.",
        reply_markup=get_consent_kb(),
        parse_mode="HTML"
    )
    await state.set_state(OnlineReception.consent)


@dp.callback_query(F.data.in_({"consent_yes", "consent_no"}), OnlineReception.consent)
async def handle_consent(callback: types.CallbackQuery, state: FSMContext):
    if callback.data == "consent_no":
        await callback.message.edit_text("Вы отклонили согласие. Заявка отменена.")
        await state.clear()
        await callback.message.answer(
            "🏛️ <b>Главное меню                                                                                                                                                </b>\n\nВыберите интересующую вас тему:",
            reply_markup=get_main_menu(),
            parse_mode="HTML"
        )
        return

    await callback.message.edit_text("Введите ваше <b>ФИО полностью</b>:", parse_mode="HTML")
    await state.set_state(OnlineReception.fio)


@dp.message(OnlineReception.fio)
async def handle_fio(message: types.Message, state: FSMContext):
    if message.text and message.text.lower() == "отмена":
        await message.answer("Заявка отменена.", reply_markup=types.ReplyKeyboardRemove())
        await state.clear()
        await message.answer(
            "🏛️ <b>Главное меню                                                                                                                                                </b>\n\nВыберите интересующую вас тему:",
            reply_markup=get_main_menu(),
            parse_mode="HTML"
        )
        return

    await state.update_data(fio=message.text.strip())
    await message.answer("🏢 Укажите место работы:")
    await state.set_state(OnlineReception.placeWork)

@dp.message(OnlineReception.placeWork)
async def handle_place_work(message: types.Message, state: FSMContext):
    if message.text and message.text.lower() == "отмена":
        await message.answer("Заявка отменена.", reply_markup=types.ReplyKeyboardRemove())
        await state.clear()
        await message.answer(
            "🏛️ <b>Главное меню                                                                                                                                                </b>\n\nВыберите интересующую вас тему:",
            reply_markup=get_main_menu(),
            parse_mode="HTML"
        )
        return

    await state.update_data(placeWork=message.text.strip())
    await message.answer("💼 Укажите вашу должность:")
    await state.set_state(OnlineReception.position)

@dp.message(OnlineReception.position)
async def handle_position(message: types.Message, state: FSMContext):
    if message.text and message.text.lower() == "отмена":
        await message.answer("Заявка отменена.", reply_markup=types.ReplyKeyboardRemove())
        await state.clear()
        await message.answer(
            "🏛️ <b>Главное меню                                                                                                                                                </b>\n\nВыберите интересующую вас тему:",
            reply_markup=get_main_menu(),
            parse_mode="HTML"
        )
        return

    await state.update_data(position=message.text.strip())
    await message.answer("📞 Укажите номер телефона или нажмите «Отправить контакт»:",
                         reply_markup=get_contact_kb())
    await state.set_state(OnlineReception.phone)

@dp.message(OnlineReception.phone)
async def handle_phone(message: types.Message, state: FSMContext):
    if message.text and message.text.lower() == "отмена":
        await message.answer("Заявка отменена.", reply_markup=types.ReplyKeyboardRemove())
        await state.clear()
        await message.answer(
            "🏛️ <b>Главное меню                                                                                                                                                </b>\n\nВыберите интересующую вас тему:",
            reply_markup=get_main_menu(),
            parse_mode="HTML"
        )
        return

    # Получаем номер из контакта или текста
    phone = message.contact.phone_number if message.contact else None
    if not phone and message.text:
        phone = message.text.strip()

    if not phone:
        await message.answer("❗ Не удалось получить номер. Введите его вручную в сообщении.")
        return

    # Очищаем номер от лишних символов
    phone = re.sub(r"[^+\d]", "", phone)

    await state.update_data(phone=phone)
    await message.answer(
        "⏰ Укажите удобное время для связи (например: Сегодня 16:00–18:00 (MSK)):",
        reply_markup=types.ReplyKeyboardRemove()
    )
    await state.set_state(OnlineReception.time)

@dp.message(OnlineReception.time)
async def handle_time(message: types.Message, state: FSMContext):
    if message.text and message.text.lower() == "отмена":
        await message.answer("Заявка отменена.", reply_markup=types.ReplyKeyboardRemove())
        await state.clear()
        await message.answer(
            "🏛️ <b>Главное меню                                                                                                                                                </b>\n\nВыберите интересующую вас тему:",
            reply_markup=get_main_menu(),
            parse_mode="HTML"
        )
        return

    await state.update_data(time=message.text.strip())
    data = await state.get_data()



    admin_chat = ADMIN_CHAT_ID  # ID чата с админом
    text = (
        "📥 <b>Новая заявка из онлайн-приемной</b>\n\n"
        f"• ФИО: {data['fio']}\n"
        f"• Место работы: {data['placeWork']}\n"
        f"• Должность: {data['position']}\n"
        f"• Телефон: {data['phone']}\n"
        f"• Время: {data['time']}\n"
        f"• Telegram: @{message.from_user.username or '—'} (ID: {message.from_user.id})"
    )
    await bot.send_message(admin_chat, text, parse_mode="HTML", disable_web_page_preview=True)

    await message.answer(
        "✅ Заявка отправлена! Администратор свяжется с вами.",
        reply_markup=types.ReplyKeyboardRemove()
    )
    await state.clear()

    await message.answer(
        "🏛️ <b>Главное меню                                                                                                                                                </b>\n\nВыберите интересующую вас тему:",
        reply_markup=get_main_menu(),
        parse_mode="HTML"
    )

# Функция для разделения текста на части
def split_text(text: str, max_length: int = MAX_LENGTH) -> list[str]:
    paragraphs = text.split("\n\n")
    chunks = []
    current = ""
    for p in paragraphs:
        if len(current) + len(p) + 2 <= max_length:
            current += p + "\n\n"
        else:
            chunks.append(current.strip())
            current = p + "\n\n"
    if current:
        chunks.append(current.strip())
    return chunks

# Основная функция отправки видео или текста
async def send_video_with_actions(callback: types.CallbackQuery, video_key: str, video_caption: str, details_key: str, back_key: str, state: FSMContext = None):
    video_file_id = VIDEO_IDS.get(video_key)
    text = DETAIL_TEXTS.get(details_key)
    back_menu = DETAIL_BACK_MENU.get(details_key, "main_menu")

    # Удаление предыдущих сообщений, если они были сохранены
    if state:
        data = await state.get_data()
        old_ids = data.get("sent_message_ids", [])
        for msg_id in old_ids:
            try:
                await bot.delete_message(chat_id=callback.message.chat.id, message_id=msg_id)
            except Exception as e:
                logging.warning(f"Не удалось удалить сообщение {msg_id}: {e}")
        await state.update_data(sent_message_ids=[])

    # Отправка видео
    if video_file_id:
        try:
            sent = await callback.message.answer_video(
                video=video_file_id,
                caption=video_caption,
                reply_markup=video_action_kb(details_key, back_key),
                parse_mode="HTML"
            )
            await callback.answer()
            return
        except Exception as e:
            logging.error(f"Ошибка при отправке видео {video_key}: {e}")
            await callback.message.answer("<i>⚠️ Ошибка при загрузке видео</i>", parse_mode="HTML")

    # Отправка текста, разбитого на части
    if text:
        chunks = split_text(text)
        sent_message_ids = []
        for i, chunk in enumerate(chunks):
            markup = back_to_menu(back_menu) if i == len(chunks) - 1 else None
            msg = await callback.message.answer(chunk, reply_markup=markup, parse_mode="HTML")
            sent_message_ids.append(msg.message_id)

        # Сохраняем ID сообщений в FSM
        if state:
            await state.update_data(sent_message_ids=sent_message_ids)
    else:
        msg = await callback.message.answer(
            "<i>⚠️ Информация временно недоступна</i>",
            reply_markup=back_to_menu("main_menu"),
            parse_mode="HTML"
        )
        if state:
            await state.update_data(sent_message_ids=[msg.message_id])

    await callback.answer()


# Главное меню с основными категориями
def get_main_menu():
    builder = InlineKeyboardBuilder()
    
    buttons = [
        ("👤 Прием на работу", "employment"),
        ("⏰ Режим работы и отпуск", "work_schedule"),
        ("🏥 Расчет больничного", "sick_leave"),
        ("💰 Оплата труда", "salary"),
        ("🤝 Общественные организации", "unions"),
        ("📋 Работа по совместительству", "part_time"),
        ("🚪 Увольнение", "dismissal"),
        ("🎓 Распределение", "distribution"),
        ("📊 Трудовой стаж", "work_experience"),
        ("📞 Онлайн-приемная", "online_reception")
    ]
    
    for text, callback_data in buttons:
        builder.add(InlineKeyboardButton(text=text, callback_data=callback_data))
    
    builder.adjust(1)
    return builder.as_markup()

# Меню для приема на работу
def get_employment_menu():
    builder = InlineKeyboardBuilder()
    
    buttons = [
        ("📋 Виды трудового договора", "employment_contract_types"),
        ("📝 Порядок приема на работу работника", "employment_procedure"),
        ("📄 Должностные (рабочие) инструкции", "job_instructions"),
        ("📅 Срок заключения контракта", "contract_term"),
        ("📋 Коллективный договор", "collective_agreement"),
        ("🔙 Назад в главное меню", "main_menu")
    ]
    
    for text, callback_data in buttons:
        builder.add(InlineKeyboardButton(text=text, callback_data=callback_data))
    
    builder.adjust(1)
    return builder.as_markup()

# Меню для режима работы и отпуска
def get_work_schedule_menu():
    builder = InlineKeyboardBuilder()
    
    buttons = [
        ("⏰ Режим рабочего времени", "work_time_regime"),
        ("☕ Перерыв для отдыха", "break_time"),
        ("🎉 Работа в праздничные дни", "holiday_work"),
        ("⏰ Сверхурочная работа", "overtime"),
        ("🏖️ Трудовые и социальные отпуска", "vacations"),
        ("⚠️ Дисциплинарные взыскания", "disciplinary_actions"),
        ("🏥 Выходной для диспансеризации", "medical_checkup_day"),
        ("🔙 Назад в главное меню", "main_menu")
    ]
    
    for text, callback_data in buttons:
        builder.add(InlineKeyboardButton(text=text, callback_data=callback_data))
    
    builder.adjust(1)
    return builder.as_markup()

# Меню для оплаты труда
def get_salary_menu():
    builder = InlineKeyboardBuilder()
    
    buttons = [
        ("💵 Условия оплаты труда", "salary_conditions"),
        ("📊 Тарифные разряды", "tariff_grades"),
        ("📋 Расчетный листок", "pay_slip"),
        ("💰 Зарплатные налоги", "salary_taxes"),
        ("📅 Сроки выплаты зарплаты", "salary_payment_terms"),
        ("💸 Замена отпуска компенсацией", "vacation_compensation"),
        ("🎁 Гарантии и компенсации", "guarantees_compensations"),
        ("🔙 Назад в главное меню", "main_menu")
    ]
    
    for text, callback_data in buttons:
        builder.add(InlineKeyboardButton(text=text, callback_data=callback_data))
    
    builder.adjust(1)
    return builder.as_markup()

# Меню для совместительства
def get_part_time_menu():
    builder = InlineKeyboardBuilder()
    
    buttons = [
        ("❓ Определение совместительства", "part_time_definition"),
        ("🏢 Внутреннее и внешнее", "internal_external"),
        ("📝 Условия приема", "part_time_conditions"),
        ("📋 Трудовой договор", "part_time_contract"),
        ("⏰ Рабочее время", "part_time_hours"),
        ("💰 Оплата совместительства", "part_time_salary"),
        ("🏖️ Отпуск совместителям", "part_time_vacation"),
        ("🚪 Увольнение совместителя", "part_time_dismissal"),
        ("🔙 Назад в главное меню", "main_menu")
    ]
    
    for text, callback_data in buttons:
        builder.add(InlineKeyboardButton(text=text, callback_data=callback_data))
    
    builder.adjust(1)
    return builder.as_markup()

# Меню для увольнения
def get_dismissal_menu():
    builder = InlineKeyboardBuilder()
    
    buttons = [
        ("📋 Виды увольнения", "dismissal_types"),
        ("🤝 Увольнение по соглашению", "mutual_dismissal"),
        ("⚖️ Основания увольнения", "dismissal_grounds"),
        ("📝 Процедура увольнения", "dismissal_procedure"),
        ("🎓 Увольнение молодого специалиста", "young_specialist_dismissal"),
        ("💰 Выплаты при увольнении", "dismissal_payments"),
        ("🔙 Назад в главное меню", "main_menu")
    ]
    
    for text, callback_data in buttons:
        builder.add(InlineKeyboardButton(text=text, callback_data=callback_data))
    
    builder.adjust(1)
    return builder.as_markup()

# Меню для распределения
def get_distribution_menu():
    builder = InlineKeyboardBuilder()

    buttons = [
        ("🎓 Понятие распределения", "distribution_concept"),
        ("🔄 Перераспределение", "redistribution_menu"),
        ("👶 Отпуск по уходу за ребенком", "childcare_leave"),
        ("📊 Работа на неполную ставку", "partial_employment"),
        ("⏱ Период прохождения", "distribution_period_menu"),
        ("🧪 Предварительные испытания", "preliminary_tests"),
        ("🏖️ Отпуск молодых специалистов", "young_specialist_vacation"),
        ("👔 Для нанимателя", "employer_info"),
        ("🔙 Назад в главное меню", "main_menu")
    ]
    
    for text, callback_data in buttons:
        builder.add(InlineKeyboardButton(text=text, callback_data=callback_data))
    
    builder.adjust(1)
    return builder.as_markup()


def get_redistribution_menu():
    builder = InlineKeyboardBuilder()

    buttons = [
        ("💍 По месту работы супруга", "redistribution_spouse"),
        ("🏭 Производственная необходимость", "redistribution_production"),
        ("⚖ Ликвидация юрлица", "redistribution_liquidation"),
        ("💸 Возврат средств", "redistribution_compensation"),
        ("🔙 Назад", "distribution")
    ]

    for text, callback_data in buttons:
        builder.add(InlineKeyboardButton(text=text, callback_data=callback_data))

    builder.adjust(1)
    return builder.as_markup()


def get_distribution_period_menu():
    builder = InlineKeyboardBuilder()

    buttons = [
        ("📅 Период прохождения работы", "distribution_period_info"),
        ("⏱ Выход на работу раньше срока", "distribution_early_start"),
        ("🔙 Назад", "distribution")
    ]

    for text, callback_data in buttons:
        builder.add(InlineKeyboardButton(text=text, callback_data=callback_data))

    builder.adjust(1)
    return builder.as_markup()


# Функция возврата в соответствующее меню
def back_to_menu(callback_data):
    builder = InlineKeyboardBuilder()
    builder.add(InlineKeyboardButton(text="🔙 Назад", callback_data=callback_data))
    return builder.as_markup()

def video_action_kb(details_key: str, back_key: str):
    builder = InlineKeyboardBuilder()
    builder.add(
        InlineKeyboardButton(text="📖 Подробнее", callback_data=f"details:{details_key}"),
        InlineKeyboardButton(text="🔙 Назад", callback_data=back_key)
    )
    return builder.as_markup()

# Обработчики команд
@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    register_user(message.from_user.id)  # сохраняем пользователя
    await message.answer(
        "🏛️ <b>Добро пожаловать!</b>\n\nВыберите интересующую вас тему:",
        reply_markup=get_main_menu(),
        parse_mode="HTML"
    )

@dp.message(Command("stats"))
async def cmd_stats(message: types.Message):
    # Проверка: только админ
    if message.chat.id == ADMIN_CHAT_ID:  # ID группы
        await message.answer(get_stats_text(), parse_mode="HTML")
    else:
        await message.answer("⛔ У вас нет прав для просмотра статистики.")

async def main():
    await bot.delete_webhook(drop_pending_updates=True)

    # Настраиваем ежедневную отправку статистики
    setup_scheduler(bot, ADMIN_CHAT_ID)

    await dp.start_polling(bot)

# Обработчики callback-запросов
@dp.callback_query(F.data.startswith("details:"))
async def handle_details(callback: types.CallbackQuery):
    key = callback.data.split(":")[1]
    text = DETAIL_TEXTS.get(key)
    back_menu = DETAIL_BACK_MENU.get(key, "main_menu")

    if text:
        await callback.message.answer(
            text,
            reply_markup=back_to_menu(back_menu),
            parse_mode="HTML"
        )
    else:
        await callback.message.answer(
            "<i>⚠️ Информация временно недоступна</i>",
            reply_markup=back_to_menu("main_menu"),
            parse_mode="HTML"
        )

    await callback.answer()


@dp.callback_query()
async def handle_callback(callback: types.CallbackQuery):
    # Главное меню
    if callback.data == "main_menu":
        try:
            await callback.message.edit_text(
                "🏛️ <b>Главное меню                                                                                                                                                </b>\n\nВыберите интересующую вас тему:",
                reply_markup=get_main_menu(),
                parse_mode="HTML"
            )
        except:
            # Если редактирование не удается (например, сообщение с видео), удаляем и отправляем новое
            await callback.message.delete()
            await callback.message.answer(
                "🏛️ <b>Главное меню                                                                                                                                                </b>\n\nВыберите интересующую вас тему:",
                reply_markup=get_main_menu(),
                parse_mode="HTML"
            )
    
    # Меню разделов
    elif callback.data == "employment":
        try:
            await callback.message.edit_text(
                "👤 <b>Прием на работу                                                                                                                                                </b>\n\nВыберите подтему:",
                reply_markup=get_employment_menu(),
                parse_mode="HTML"
            )
        except:
            await callback.message.delete()
            await callback.message.answer(
                "👤 <b>Прием на работу                                                                                                                                                </b>\n\nВыберите подтему:",
                reply_markup=get_employment_menu(),
                parse_mode="HTML"
            )
    
    elif callback.data == "work_schedule":
        try:
            await callback.message.edit_text(
                "⏰ <b>Режим рабочего времени и трудовой отпуск                                                                                                                                                </b>\n\nВыберите подтему:",
                reply_markup=get_work_schedule_menu(),
                parse_mode="HTML"
            )
        except:
            await callback.message.delete()
            await callback.message.answer(
                "⏰ <b>Режим рабочего времени и трудовой отпуск                                                                                                                                                </b>\n\nВыберите подтему:",
                reply_markup=get_work_schedule_menu(),
                parse_mode="HTML"
            )
    
    elif callback.data == "salary":
        try:
            await callback.message.edit_text(
                "💰 <b>Оплата труда                                                                                                                                                </b>\n\nВыберите подтему:",
                reply_markup=get_salary_menu(),
                parse_mode="HTML"
            )
        except:
            await callback.message.delete()
            await callback.message.answer(
                "💰 <b>Оплата труда                                                                                                                                                </b>\n\nВыберите подтему:",
                reply_markup=get_salary_menu(),
                parse_mode="HTML"
            )
    
    elif callback.data == "part_time":
        try:
            await callback.message.edit_text(
                "📋 <b>Работа по совместительству                                                                                                                                                </b>\n\nВыберите подтему:",
                reply_markup=get_part_time_menu(),
                parse_mode="HTML"
            )
        except:
            await callback.message.delete()
            await callback.message.answer(
                "📋 <b>Работа по совместительству                                                                                                                                                </b>\n\nВыберите подтему:",
                reply_markup=get_part_time_menu(),
                parse_mode="HTML"
            )
    
    elif callback.data == "dismissal":
        try:
            await callback.message.edit_text(
                "🚪 <b>Увольнение                                                                                                                                                </b>\n\nВыберите подтему:",
                reply_markup=get_dismissal_menu(),
                parse_mode="HTML"
            )
        except:
            await callback.message.delete()
            await callback.message.answer(
                "🚪 <b>Увольнение                                                                                                                                                </b>\n\nВыберите подтему:",
                reply_markup=get_dismissal_menu(),
                parse_mode="HTML"
            )
    
    elif callback.data == "distribution":
        try:
            await callback.message.edit_text(
                "🎓 <b>Распределение                                                                                                                                                </b>\n\nВыберите подтему:",
                reply_markup=get_distribution_menu(),
                parse_mode="HTML"
            )
        except:
            await callback.message.delete()
            await callback.message.answer(
                "🎓 <b>Распределение                                                                                                                                                </b>\n\nВыберите подтему:",
                reply_markup=get_distribution_menu(),
                parse_mode="HTML"
            )


    elif callback.data == "redistribution_menu":
        try:
            await callback.message.edit_text(
                "📂 <b>Перераспределение — уточняющие вопросы                                                                                                                                                </b>\n\nВыберите подтему:",
                reply_markup=get_redistribution_menu(),
                parse_mode="HTML"
            )
        except:
            await callback.message.delete()
            await callback.message.answer(
                "📂 <b>Перераспределение — уточняющие вопросы                                                                                                                                                 </b>\n\nВыберите подтему:",
                reply_markup=get_redistribution_menu(),
                parse_mode="HTML"
            )

    elif callback.data == "distribution_period_menu":
        try:
            await callback.message.edit_text(
                "📅 <b>Период прохождения — уточняющие вопросы                                                                                                                                                </b>\n\nВыберите подтему:",
                reply_markup=get_distribution_period_menu(),
                parse_mode="HTML"
            )
        except:
            await callback.message.delete()
            await callback.message.answer(
                "📅 <b>Период прохождения — уточняющие вопросы                                                                                                                                                 </b>\n\nВыберите подтему:",
                reply_markup=get_distribution_period_menu(),
                parse_mode="HTML"
            )

    # ====== ОБРАБОТКА ИНФОРМАЦИОННЫХ РАЗДЕЛОВ ======
    
    # --- ПРИЕМ НА РАБОТУ ---
    elif callback.data == "employment_contract_types":
        await send_video_with_actions(
            callback=callback,
            video_key="employment_contract_types",
            video_caption="🎬 Виды трудового договора и контракт",
            details_key="employment_contract_types",
            back_key="employment"
        )

    elif callback.data == "employment_procedure":
        await send_video_with_actions(
            callback=callback,
            video_key="employment_procedure",
            video_caption="🎬 Порядок приема на работу работника",
            details_key="employment_procedure",
            back_key="employment"
        )

    elif callback.data == "job_instructions":
        await send_video_with_actions(
            callback=callback,
            video_key="job_instructions",
            video_caption="🎬 Должностные (рабочие) иснтрукции",
            details_key="job_instructions",
            back_key="employment"
        )

    elif callback.data == "contract_term":
        await send_video_with_actions(
            callback=callback,
            video_key="contract_term",
            video_caption="🎬 Срок заключения контракта",
            details_key="contract_term",
            back_key="employment"
        )

    elif callback.data == "collective_agreement":
        await send_video_with_actions(
            callback=callback,
            video_key="collective_agreement",
            video_caption="🎬 Коллективный договор",
            details_key="collective_agreement",
            back_key="employment"
        )

    # --- РЕЖИМ РАБОТЫ И ОТПУСК ---
    elif callback.data == "work_time_regime":
        await send_video_with_actions(
            callback=callback,
            video_key="work_time_regime",
            video_caption="🎬 Режим рабочего времени, трудовой распорядок",
            details_key="work_time_regime",
            back_key="work_schedule"
        )

    elif callback.data == "break_time":
        await send_video_with_actions(
            callback=callback,
            video_key="break_time",
            video_caption="🎬 Перерыв для отдыха и питания",
            details_key="break_time",
            back_key="work_schedule"
        )

    elif callback.data == "holiday_work":
        await send_video_with_actions(
            callback=callback,
            video_key="holiday_work",
            video_caption="🎬 Работа и отдых в государственные праздники, праздничные и выходные дни",
            details_key="holiday_work",
            back_key="work_schedule"
        )

    elif callback.data == "overtime":
        await send_video_with_actions(
            callback=callback,
            video_key="overtime",
            video_caption="🎬 Сверхурочная работа",
            details_key="overtime",
            back_key="work_schedule"
        )

    elif callback.data == "vacations":
        await send_video_with_actions(
            callback=callback,
            video_key="vacations",
            video_caption="🎬 Трудовые и социальные отпуска",
            details_key="vacations",
            back_key="work_schedule"
        )

    elif callback.data == "disciplinary_actions":
        await send_video_with_actions(
            callback=callback,
            video_key="disciplinary_actions",
            video_caption="🎬 Виды дисциплинарных взысканий и порядок их применения",
            details_key="disciplinary_actions",
            back_key="work_schedule"
        )

    elif callback.data == "medical_checkup_day":
        await send_video_with_actions(
            callback=callback,
            video_key="medical_checkup_day",
            video_caption="🎬 Выходной день для прохождения диспансеризации",
            details_key="medical_checkup_day",
            back_key="work_schedule"
        )

    # --- ОПЛАТА ТРУДА ---
    elif callback.data == "salary_conditions":
        await send_video_with_actions(
            callback=callback,
            video_key="salary_conditions",
            video_caption="🎬 Условия оплаты труда, установленные законодательством (тарифный оклад, повышающее коэффициенты), и иные выплаты (стимулирующие и компенсирующие)",
            details_key="salary_conditions",
            back_key="salary"
        )

    elif callback.data == "tariff_grades":
        await send_video_with_actions(
            callback=callback,
            video_key="tariff_grades",
            video_caption="🎬 Тарифные разряд",
            details_key="tariff_grades",
            back_key="salary"
        )

    elif callback.data == "pay_slip":
        await send_video_with_actions(
            callback=callback,
            video_key="pay_slip",
            video_caption="🎬 Содержание расчетного листка работника",
            details_key="pay_slip",
            back_key="salary"
        )

    elif callback.data == "salary_taxes":
        await send_video_with_actions(
            callback=callback,
            video_key="salary_taxes",
            video_caption="🎬 Зарплатные налоги",
            details_key="salary_taxes",
            back_key="salary"
        )

    elif callback.data == "salary_payment_terms":
        await send_video_with_actions(
            callback=callback,
            video_key="salary_payment_terms",
            video_caption="🎬 Сроки выплаты заработной платы",
            details_key="salary_payment_terms",
            back_key="salary"
        )

    elif callback.data == "vacation_compensation":
        await send_video_with_actions(
            callback=callback,
            video_key="vacation_compensation",
            video_caption="🎬 Замена трудового отпуска денежной компенсацией",
            details_key="vacation_compensation",
            back_key="salary"
        )

    elif callback.data == "guarantees_compensations":
        await send_video_with_actions(
            callback=callback,
            video_key="guarantees_compensations",
            video_caption="🎬 Гарантии и компенсации",
            details_key="guarantees_compensations",
            back_key="salary"
        )

    # --- БОЛЬНИЧНЫЙ ---
    
    elif callback.data == "sick_leave":
        await send_video_with_actions(
            callback=callback,
            video_key="sick_leave",
            video_caption="🎬 Расчет пособий по временной нетрудоспособности (больничный)",
            details_key="sick_leave",
            back_key="main_menu"
        )

    elif callback.data == "unions":
        text = """🤝 <b>Членство в общественных организациях</b>

<b>Основные принципы:</b>
• Членство в общественных организациях добровольное
• Регулируется Законом "Об общественных объединениях"
• Все согласно уставам организаций

<b>Профсоюз работников образования и науки:</b>
• Могут вступать работники от 14 лет
• Признание устава и уплата членских взносов
• Активная жизненная позиция приветствуется

<b>Шаги для вступления в профсоюз:</b>
1. Консультация с председателем ППО
2. Написание заявления о приеме
3. Заявление об удержании 1% зарплаты
4. Получение членского билета и изучение устава

<b>Важно:</b> Членство в профсоюзе дает дополнительные социальные гарантии и защиту трудовых прав"""
        await callback.message.edit_text(text, reply_markup=back_to_menu("main_menu"), parse_mode="HTML")

    elif callback.data == "work_experience":
        await send_video_with_actions(
            callback=callback,
            video_key="work_experience",
            video_caption="🎬 Трудовой стаж (стаж, дающий право на пенсию)",
            details_key="work_experience",
            back_key="main_menu"
        )

    # --- СОВМЕСТИТЕЛЬСТВО ---
    elif callback.data == "part_time_definition":
        await send_video_with_actions(
            callback=callback,
            video_key="part_time_definition",
            video_caption="🎬 Определение работы по совместительству",
            details_key="part_time_definition",
            back_key="part_time"
        )

    elif callback.data == "internal_external":
        await send_video_with_actions(
            callback=callback,
            video_key="internal_external",
            video_caption="🎬 Внутреннее и внешнее совместительство",
            details_key="internal_external",
            back_key="part_time"
        )

    elif callback.data == "part_time_conditions":
        await send_video_with_actions(
            callback=callback,
            video_key="part_time_conditions",
            video_caption="🎬 Условия и порядок приема на работу по совместительству",
            details_key="part_time_conditions",
            back_key="part_time"
        )

    elif callback.data == "part_time_contract":
        await send_video_with_actions(
            callback=callback,
            video_key="part_time_contract",
            video_caption="🎬 Заключение трудового договора по совместительству",
            details_key="part_time_contract",
            back_key="part_time"
        )

    elif callback.data == "part_time_hours":
        await send_video_with_actions(
            callback=callback,
            video_key="part_time_hours",
            video_caption="🎬 Рабочее время при совместительстве",
            details_key="part_time_hours",
            back_key="part_time"
        )

    elif callback.data == "part_time_salary":
        await send_video_with_actions(
            callback=callback,
            video_key="part_time_salary",
            video_caption="🎬 Оплата за работу по совместительству",
            details_key="part_time_salary",
            back_key="part_time"
        )

    elif callback.data == "part_time_vacation":
        await send_video_with_actions(
            callback=callback,
            video_key="part_time_vacation",
            video_caption="🎬 Трудовой отпуск совместителям",
            details_key="part_time_vacation",
            back_key="part_time"
        )

    elif callback.data == "part_time_dismissal":
        await send_video_with_actions(
            callback=callback,
            video_key="part_time_dismissal",
            video_caption="🎬 Увольнение с работы по совместительству",
            details_key="part_time_dismissal",
            back_key="part_time"
        )

    # --- УВОЛЬНЕНИЕ ---
    elif callback.data == "dismissal_types":
        await send_video_with_actions(
            callback=callback,
            video_key="dismissal_types",
            video_caption="🎬 Виды увольнения",
            details_key="dismissal_types",
            back_key="dismissal"
        )

    elif callback.data == "mutual_dismissal":
        await send_video_with_actions(
            callback=callback,
            video_key="mutual_dismissal",
            video_caption="🎬 Увольнение работника по соглашению сторон",
            details_key="mutual_dismissal",
            back_key="dismissal"
        )

    elif callback.data == "dismissal_grounds":
        await send_video_with_actions(
            callback=callback,
            video_key="dismissal_grounds",
            video_caption="🎬 Основания для увольнения работника",
            details_key="dismissal_grounds",
            back_key="dismissal"
        )

    elif callback.data == "dismissal_procedure":
        await send_video_with_actions(
            callback=callback,
            video_key="dismissal_procedure",
            video_caption="🎬 Процедура увольнения",
            details_key="dismissal_procedure",
            back_key="dismissal"
        )

    elif callback.data == "young_specialist_dismissal":
        await send_video_with_actions(
            callback=callback,
            video_key="young_specialist_dismissal",
            video_caption="🎬 Увольнение молодого специалиста",
            details_key="young_specialist_dismissal",
            back_key="dismissal"
        )

    elif callback.data == "dismissal_payments":
        await send_video_with_actions(
            callback=callback,
            video_key="dismissal_payments",
            video_caption="🎬 Выплаты при увольнении",
            details_key="dismissal_payments",
            back_key="dismissal"
        )

    # --- РАСПРЕДЕЛЕНИЕ ---
    elif callback.data == "distribution_concept":
        await send_video_with_actions(
            callback=callback,
            video_key="distribution_concept",
            video_caption="🎬 Понятие распределения, статус молодого специалиста",
            details_key="distribution_concept",
            back_key="distribution"
        )

    elif callback.data == "redistribution_spouse":
        await send_video_with_actions(
            callback=callback,
            video_key="redistribution_spouse",
            video_caption="🎬 Можно ли перераспределиться по месту работы супруга, если вышла замуж?",
            details_key="redistribution_spouse",
            back_key="redistribution_menu"
        )

    elif callback.data == "redistribution_production":
        await send_video_with_actions(
            callback=callback,
            video_key="redistribution_production",
            video_caption="🎬 Можно ли перевести молодого специалиста в связи с производственной необходимостью на работу, не предусмотренную трудовым договором?",
            details_key="redistribution_production",
            back_key="redistribution_menu"
        )

    elif callback.data == "redistribution_liquidation":
        await send_video_with_actions(
            callback=callback,
            video_key="redistribution_liquidation",
            video_caption="🎬 Если юрлицо ликвидировано до окончания срока отработки, что дальше?",
            details_key="redistribution_liquidation",
            back_key="redistribution_menu"
        )

    elif callback.data == "redistribution_compensation":
        await send_video_with_actions(
            callback=callback,
            video_key="redistribution_compensation",
            video_caption="🎬 Молодому специалисту придётся выплатить средства за обучение или его перераспределят?",
            details_key="redistribution_compensation",
            back_key="redistribution_menu"
        )

    elif callback.data == "distribution_period_info":
        await send_video_with_actions(
            callback=callback,
            video_key="distribution_period_info",
            video_caption="🎬 Период прохождения работы по распределению",
            details_key="distribution_period_info",
            back_key="distribution_period_menu"
        )

    elif callback.data == "distribution_early_start":
        await send_video_with_actions(
            callback=callback,
            video_key="distribution_early_start",
            video_caption="🎬 Можно ли выйти на работу раньше указанного в направлении времени? Как тогда будет рассчитываться отработка?",
            details_key="distribution_early_start",
            back_key="distribution_period_menu"
        )

    elif callback.data == "childcare_leave":
        await send_video_with_actions(
            callback=callback,
            video_key="childcare_leave",
            video_caption="🎬 Отпуск по уходу за ребенком, прохождение службы в армии во время распределения ",
            details_key="childcare_leave",
            back_key="distribution"
        )

    elif callback.data == "partial_employment":
        await send_video_with_actions(
            callback=callback,
            video_key="partial_employment",
            video_caption="🎬 Работа на 0,5 или 0,25 ставки при распределении",
            details_key="partial_employment",
            back_key="distribution"
        )

    elif callback.data == "preliminary_tests":
        await send_video_with_actions(
            callback=callback,
            video_key="preliminary_tests",
            video_caption="🎬 Предварительные испытания при распределении",
            details_key="preliminary_tests",
            back_key="distribution"
        )

    elif callback.data == "young_specialist_vacation":
        await send_video_with_actions(
            callback=callback,
            video_key="young_specialist_vacation",
            video_caption="🎬 Отпуск у молодых специалистов",
            details_key="young_specialist_vacation",
            back_key="distribution"
        )

    elif callback.data == "employer_info":
        await send_video_with_actions(
            callback=callback,
            video_key="employer_info",
            video_caption="🎬 Для нанимателя, принимающего молодого специалиста",
            details_key="employer_info",
            back_key="distribution"
        )

    await callback.answer()

# Запуск бота
async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
