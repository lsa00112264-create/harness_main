import pandas as pd
from json_generator import *
import json
from config import Config_harness
from pins_utils import PinsPlacment
import sys

# Получаем путь к директории, в которой находится запускаемый файл
dir_path = os.path.dirname(os.path.abspath(sys.argv[0]))

# Проверяем, передан ли аргумент
if len(sys.argv) > 1:
    if os.path.isdir(sys.argv[1]):
        dir_path = sys.argv[1]


# Меняем рабочую директорию
os.chdir(dir_path)

# Создание обьекта настроек
config = Config_harness()

# Путь сохранения проектов

projects_path = "projects/"


# Если папки нет, создаем её
if not os.path.exists(projects_path):
    os.makedirs(projects_path)


while 1:
    print("\nВарианты действий:",
          "\n\t1. Создать пустой проект",
          "\n\t2. Поиск разьемов в pdf(svg) и создание таблицы для их сопоставления",
          "\n\t3. Создание JSON файла",
          "\n\t4. Создать Excel с шаблоном распределения контактов"
          "\n\t5. Создать JSON и SVG разъемов",
          "\n\t6. Создать SVG картонок"
          "\n\t7. Выход\n\n")
    
    input_variant = int(input("Введите номер пункта меню: "))

    if input_variant == 1:
        name_project = input("\nВведите название проекта: ")

        if not os.path.exists(f"{projects_path}{name_project}"):
            os.makedirs(f"{projects_path}{name_project}")
            os.mkdir(f"{projects_path}{name_project}/input")
            os.mkdir(f"{projects_path}{name_project}/output")
            os.mkdir(f"{projects_path}{name_project}/output/connectors")

            # Создание пустой таблицы соединений
            empty_connections_df = pd.DataFrame([['','','','']], columns=['Откуда идет', 'Куда поступает','Данные провода', 'Очередь раскладки'])
            empty_connections_df.to_excel(f"{projects_path}{name_project}/input/input_connections_{name_project}.xlsx") 

            # Создание пустой таблицы с данными о проводах
            empty_wires_df = pd.DataFrame([['','','','']], columns=['Обозначение', 'Название', 'Диаметр', 'TU'])
            empty_wires_df.to_excel(f"{projects_path}{name_project}/input/wires_{name_project}.xlsx")

            # Создание пустой таблицы с обьеденений разъемов
            group_connectors_df = pd.DataFrame([['']], columns=['Название разъема'])
            group_connectors_df.to_excel(f"{projects_path}{name_project}/input/group_connectors_{name_project}.xlsx")

            # Создание JSON с параметрами
            with open(f"{projects_path}{name_project}/input/config.json", 'w', encoding='utf-8') as f:
                json.dump(Config_harness.generate_configs_data
                (), f, ensure_ascii=False, indent=4)

            print("Проект создан")

        else:
            print("Ошибка: Проект с таким именем уже существует")

    if input_variant == 2:
        name_project = input("\nВведите название проекта: ")
        if not os.path.exists(f"{projects_path}{name_project}"):
            print("Ошибка: Проекта с таким именем не существует")
            continue
        
        # Чтение файла с параметрами
        with open(f"{projects_path}{name_project}/input/config.json", 'r', encoding='utf-8') as f:
            config_data = json.load(f)
        config.update_config(config_data)

        parse_file_path = f"{projects_path}{name_project}/input/{name_project}." + ("svg" if config.config_search_connector.type_parse_file == "svg" else "pdf")
    

        # Получение координат сегментов с PDF, определение местоположения разьемов, пересчет координат сегментов жгута и точек (маштабирование, смещение, инвертирование оси y)
        segments_df, df_unique_point = get_segments_from_file(parse_file_path, config.config_search_connector.color_line, config.config_search_connector.scale_coordinates, config.config_search_connector.offset_x, config.config_search_connector.offset_y, config.config_search_connector.convert_y, config.config_search_connector.type_parse_file)

        # Замена имени разьемов по таблице
        connectors_df = read_connectors(df_unique_point, f'{projects_path}{name_project}/output/connectors_{name_project}.xlsx', False)

        # Обьявление всех точек
        points, connector_indexes = create_points(segments_df, connectors_df, config.config_search_connector.rounding_to, config.config_search_connector.max_offset_label)

        # Сопоставление точек (по индексам) с сегментами
        segments = init_segments(points, segments_df, config.config_search_connector.rounding_to)

        # Создание изображения жгута
        generate_harness_image(segments, points, f"{projects_path}{name_project}/output/harness_{name_project}.jpg")

        print(f'Созданы изображение жгута и таблица со списоком разьемов\nВ таблицу необходимо внести настоящее название разьемов и их тип')
    
    if input_variant == 3:
        name_project = input("\nВведите название проекта: ")
        
        if not os.path.exists(f"{projects_path}{name_project}"):
            print("Ошибка: Проекта с таким именем не существует")
            continue

        # Чтение файла с параметрами
        with open(f"{projects_path}{name_project}/input/config.json", 'r', encoding='utf-8') as f:
            config_data = json.load(f)
        config.update_config(config_data)

        # Объявление путей
        parse_file_path = f"{projects_path}{name_project}/input/{name_project}." + ("pdf" if config.config_json_generate.type_parse_file == "pdf" else "svg")
        connections_path = f"{projects_path}{name_project}/input/input_connections_{name_project}.xlsx"
        image_save_path = f"{projects_path}{name_project}/output/harness_{name_project}.jpg"
        json_save_path = f"{projects_path}{name_project}/output/harness_{name_project}.json"
        connections_save_path = f"{projects_path}{name_project}/output/connections_{name_project}.xlsx"
        connections_quantity_save_path = f"{projects_path}{name_project}/output/quantity_pins_{name_project}.xlsx"
        replace_name_path =f"{projects_path}{name_project}/output/connectors_{name_project}.xlsx" # Если замена не нужна, оставить пустую строку
        wire_names_path = f"{projects_path}{name_project}/input/wires_{name_project}.xlsx" # Если имена проводов в connections, оставить пустую строку
        replace_pins_save_path = f"{projects_path}{name_project}/output/replace_pins_{name_project}.xlsx"
        connector_images_save_dir = f"{projects_path}{name_project}/output/connectors"
        group_connectors_path = f"{projects_path}{name_project}/input/group_connectors_{name_project}.xlsx"
        

        # Получение списка соединений и разьемов из необработанной таблицы
        connections, connectors = get_connections_from_excel(connections_path, config.config_json_generate.delete_connections_dublicate) 

        # Получение информации о разьмах (количество используемых контактов и количество приходящих соединений)
        data_quantity_connectors = get_pin_quantity(connections, connectors) 
        connectors_quantity_df = pd.DataFrame(data_quantity_connectors, columns=['Название разъема', 'Используемые контакты', 'Количество используемых контактов(без повторений контактов)', 'Количество используемых контактов(с повторением контакта)'])
        connectors_quantity_df.to_excel(connections_quantity_save_path) 

        # Группировка соединений по электрическим связям
        connections_group = grouping(connections)

        # Замена номеров контактов на уникальные и создание таблицы сопоставления реальных номеров с новыми номерами
        if config.config_json_generate.generate_unique_pins:
            connections_group_with_replace_pins, replace_pins_data, replace_pins = replace_pin(connections_group)
            connections_df = pd.DataFrame(connections_group_with_replace_pins, columns=['индекс', 'Откуда идет', 'Куда поступает', 'Данные провода', 'Очередь раскладки'])
            replace_pins_data_df = pd.DataFrame(replace_pins_data, columns=['Название разьема', 'Фактический номер пина', 'Номер пина в имитаторе'])
            replace_pins_data_df.to_excel(replace_pins_save_path)

            # Генерация изображений разьемов
            generate_connectors_image(replace_pins, connector_images_save_dir)
        else:
            connections_group_without_replace_pins = generate_connections(connections_group)
            connections_df = pd.DataFrame(connections_group_without_replace_pins, columns=['индекс', 'Откуда идет', 'Куда поступает', 'Данные провода', 'Очередь раскладки'])
            
        # Создание подразьемов, если установлен флаг
        # TODO: Исправить: брать не connections_group_without_replace_pins, а connections_df
        if config.config_json_generate.group_connectors:
            connections_group_without_replace_pins_group = add_subconnectors(connections_group_without_replace_pins, config.config_json_generate.group_connectors, config.config_json_generate.group_connectors_separator, group_connectors_path)
            connections_df = pd.DataFrame(connections_group_without_replace_pins_group, columns=['индекс', 'Откуда идет', 'Подразъем(откуда)', 'Куда поступает', 'Подразъем(куда)', 'Данные провода', 'Очередь раскладки'])
        
        # Удаление перемычек в разьемах, если флаг установлен
        if config.config_json_generate.delete_conections_with_identical_connectors:
            connections_df = delete_identical(connections_df)


        # Сохранение соединений в Excel
        connections_df.to_excel(connections_save_path)
        

        # Получение координат сегментов с PDF, определение местоположения разьемов, пересчет координат сегментов жгута (маштабирование, смещение, инвертирование оси y)
        segments_df, df_unique_point = get_segments_from_file(parse_file_path, config.config_json_generate.color_line, config.config_json_generate.scale_coordinates, config.config_json_generate.offset_x, config.config_json_generate.offset_y, config.config_json_generate.convert_y, config.config_json_generate.type_parse_file)

        # Пересчет координат разьемов, замена имени разьемов по таблице
        connectors_df = read_connectors(df_unique_point, replace_name_path, True)

        # Обьявление всех точек
        points, connector_indexes = create_points(segments_df, connectors_df, config.config_json_generate.rounding_to, config.config_json_generate.max_offset_label)

        # Сопоставление точек (по индексам) с сегментами
        segments = init_segments(points, segments_df, config.config_json_generate.rounding_to)

        # Добавление сегментов в жгут, без оплетки, если разьем длинный
        # points, segments, connector_indexes, segments_without_case = add_long_wire_to_harness(points, segments, connector_indexes, max_length_wire)

        # Подсчет самого короткого пути для каждой пары разьемов
        shortest_paths, graph = create_graph(segments, points)

        # Создание изображения жгута
        generate_harness_image(segments, points, image_save_path)

        # Получение информации о проводах из таблицы
        wire_names = get_wires_name(connections_df, wire_names_path)

        # Генерация JSON файла
        generate_json(wire_names, connections_df, graph, shortest_paths, connector_indexes, points,
                        None, config.config_json_generate.flag_add_long_wire_to_harness, config.config_json_generate.add_first_and_last_points,
                        replace_name_path, json_save_path, config.config_json_generate.group_connectors, config.config_json_generate.add_not_solder_field,
                        config.config_json_generate.min_length_wire_jumper_to_body_harness)
    
    
    if input_variant == 4:
        name_project = input("\nВведите название проекта: ")
        
        if not os.path.exists(f"{projects_path}{name_project}"):
            print("Ошибка: Проекта с таким именем не существует")
            continue

        if not os.path.exists(f"{projects_path}{name_project}/Имитаторы"):
            os.makedirs(f"{projects_path}{name_project}/Имитаторы")

        imitators_pins_save_path = f"{projects_path}{name_project}/Имитаторы/pins_placement_{name_project}.xlsx"
        connections_save_path = f"{projects_path}{name_project}/output/connections_{name_project}.xlsx"

        connections_df = pd.read_excel(connections_save_path)

        # Создание шаблонного файла для расставления контактов
        PinsPlacment.pins_from_connetions(connections_df, imitators_pins_save_path)


    if input_variant == 5:
        name_project = input("\nВведите название проекта: ")
        
        if not os.path.exists(f"{projects_path}{name_project}"):
            print("Ошибка: Проекта с таким именем не существует")
            continue
        
        if not os.path.exists(f"{projects_path}{name_project}/Имитаторы"):
            os.makedirs(f"{projects_path}{name_project}/Имитаторы")

        imitators_pins_save_path = f"{projects_path}{name_project}/Имитаторы/pins_placement_{name_project}.xlsx"
        imitators_save_folder = f"{projects_path}{name_project}/Имитаторы/"
        
        PinsPlacment.generate_json(imitators_pins_save_path, imitators_save_folder, name_project)

    if input_variant == 6:
        name_project = input("\nВведите название проекта: ")
        
        if not os.path.exists(f"{projects_path}{name_project}"):
            print("Ошибка: Проекта с таким именем не существует")
            continue
        
        if not os.path.exists(f"{projects_path}{name_project}/SVG картонок"):
            os.makedirs(f"{projects_path}{name_project}/SVG картонок")

        svg_pin_placement_save_dir = f"{projects_path}{name_project}/SVG картонок"
        imitators_save_folder = f"{projects_path}{name_project}/Имитаторы"

        PinsPlacment.draw_pin_placement_svg(imitators_save_folder, svg_pin_placement_save_dir)

    if input_variant == 7:
        break
