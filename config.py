

class Config__:
    def __init__(self):
        # Константы отступа от координатных осей
        self.offset_x = 100
        self.offset_y = 100

        self.max_offset_label = 10 # Максимальное расстояние отступа label названия разьема от узла (используется при соотношения label c узлами)

        self.flag_add_long_wire_to_harness = False # Добававлять длинные провода в жгут
        self.max_length_wire = 30 # Максималная длина провода, вне жгута, после которой этот провод собирается в жгут (в мм.)

        self.convert_y = True

        self.scale_coordinates = (1/3.7786) * 4 # Масштаб
        self.rounding_to = -1 # Округление координат (-1 -- округление до 10)
        self.add_first_and_last_points = True # Добавление первой и последней точки в маршруте
        self.delete_connections_dublicate = False # # Удаление соединений с одинаковыми связями и проводами
        self.delete_conections_with_identical_connectors = True # Удаление перемычек
        self.generate_unique_pins = False # Создавать уникальные номера пинов (чтоб не было повторяющихся пинов)
        self.add_not_solder_field = True # Добавить поле "notsolder" в json тем соединениям, где стоит *

        # Обьеденять в один разьем несколько разьемов. Если 0 элемент по разделителю содержится в таблице group_connectors
        self.group_connectors = False
        self.group_connectors_separator = "-"

        # Цвет линий
        self.color_line_in_pdf = [0, 0, 0]

        

    def update_config(self, config_data): # NOTE: Добавить проверку на правильный тип
        for config_name in config_data:
            if config_name == "Инвертирование оси Y":
                self.convert_y = config_data["Инвертирование оси Y"]
            elif config_name == "Масштаб":
                self.scale_coordinates = config_data["Масштаб"]
                self.scale_coordinates *= 0.26458 # Перевод из пикселей в миллиметры
            elif config_name == "Округление":
                self.rounding_to = config_data["Округление"]
            elif config_name == "Удаление перемычек":
                self.delete_conections_with_identical_connectors = config_data["Удаление перемычек"]
            elif config_name == "Создание уникальных номеров контактов":
                self.generate_unique_pins = config_data["Создание уникальных номеров контактов"]
            elif config_name == "Добавить поле 'notsolder'":
                self.add_not_solder_field = config_data["Добавить поле 'notsolder'"]
            elif config_name == "Объеденить в один разъем по разделителю":
                self.group_connectors = config_data["Объеденить в один разъем по разделителю"]
            elif config_name == "Разделитель":
                self.group_connectors_separator = config_data["Разделитель"]
            elif config_name == "Цвет линии в PDF":
                self.color_line_in_pdf = config_data["Цвет линии в PDF"]
            else:
                raise


class Config_harness:
    def __init__(self):
        self.config_search_connector = Config__()
        self.config_json_generate = Config__()

    def generate_configs_data():
        default_config = {
            "Поиск разъемов":{
                "Инвертирование оси Y": False,
                "Масштаб": (1/3.7786),
                "Округление": -1,
                "Цвет линии в PDF": (0, 0, 0)
            },
            "Создание JSON":{
                "Инвертирование оси Y": True,
                "Масштаб": (1/3.7786) * 4,
                "Округление": -1,
                "Удаление перемычек": True,
                "Создание уникальных номеров контактов": False,
                "Добавить поле 'notsolder'": True,
                "Объеденить в один разъем по разделителю": True,
                "Разделитель": "-",
                "Цвет линии в PDF": (0, 0, 0)
            }
        }

        return default_config
    
    def update_config(self, config_data):
        if "Поиск разъемов" in config_data:
            self.config_search_connector.update_config(config_data["Поиск разъемов"])
        else:
            raise
        
        if "Создание JSON" in config_data:
            self.config_json_generate.update_config(config_data["Создание JSON"])
        else:
            raise