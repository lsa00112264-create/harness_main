import pandas as pd
import numpy as np 
import networkx as nx
import json
import re
import zlib
from PIL import ImageFont, ImageDraw, Image
import os
from svg_parser import SVG_harness_parse


## -------------------------------- ##
## --- Класс для хранения точек --- ##
## -------------------------------- ##

class Point:
    def __init__(self, x, y, status=0, name=""):
        self.x = x
        self.y = y
        self.set_status(status)
        self.set_name(name)

    def set_status(self, status):
        # status:
        #   0 - не задан
        #   1 - точка распушения
        #   2 - промежуточная точка жгута
        #   3 - точка завершения провода
        #   4 - точка распушения без оплетки
        if status in (0, 1, 2, 3, 4):
            self.status = status
        else:
            self.status = 0

    def set_name(self, name):
        if isinstance(name, str):
            self.name = name
        else:
            self.name = ""

    def get_distance(self, second_point):
        return ((self.x - second_point.x)**2 + (self.y - second_point.y)**2)**(0.5)
    
#--------------------------------------------------#
# Получение необработанной таблицы соединений
#--------------------------------------------------#
def get_connections_from_excel(connections_path, delete_connections_dublicate: bool):
    df_connections_input = pd.read_excel(connections_path)
    df_connections_input = df_connections_input.dropna(subset=['Откуда идет', 'Куда поступает'])

    # для поддержки таблиц без столбца "Очередь раскладки"
    if 'Очередь раскладки' not in df_connections_input:
        df_connections_input['Очередь раскладки'] = -1
    df_connections_input['Очередь раскладки'] = df_connections_input['Очередь раскладки'].fillna(-1)

    df_connections_input.dropna(axis='columns',how='all', inplace=True)

    # Замена русских букв на английские
    # TODO: Добаить замену всех символов
    df_connections_input['Откуда идет'] = df_connections_input['Откуда идет'].str.replace('Х','X')
    df_connections_input['Куда поступает'] = df_connections_input['Куда поступает'].str.replace('Х','X')

    df_connections_input['Откуда идет'] = df_connections_input['Откуда идет'].str.replace('К','K')
    df_connections_input['Куда поступает'] = df_connections_input['Куда поступает'].str.replace('К','K')

    df_connections_input['Откуда идет'] = df_connections_input['Откуда идет'].str.replace('А','A')
    df_connections_input['Куда поступает'] = df_connections_input['Куда поступает'].str.replace('А','A')

    df_connections_input['Откуда идет'] = df_connections_input['Откуда идет'].str.replace('Т','T')
    df_connections_input['Куда поступает'] = df_connections_input['Куда поступает'].str.replace('Т','T')

    df_connections_input['Откуда идет'] = df_connections_input['Откуда идет'].str.replace('М','M')
    df_connections_input['Куда поступает'] = df_connections_input['Куда поступает'].str.replace('М','M')

    df_connections_input['Откуда идет'] = df_connections_input['Откуда идет'].str.replace('В','B')
    df_connections_input['Куда поступает'] = df_connections_input['Куда поступает'].str.replace('В','B')

    df_connections_input['Откуда идет'] = df_connections_input['Откуда идет'].str.replace(' ','')
    df_connections_input['Куда поступает'] = df_connections_input['Куда поступает'].str.replace(' ','')

    # Удаление соединений с одинаковыми связями и проводами
    if delete_connections_dublicate:
        df_connections_input = df_connections_input.drop_duplicates(subset=['Откуда идет', 'Куда поступает', 'Данные провода', 'Очередь раскладки'], keep=False)

    connectors = {} # Список со всеми разьемаи
    connections = []
    for index, row in df_connections_input.iterrows():
        # Поиск всех разьемов в столбце "Откуда идет"
        if (len(row['Откуда идет'].split(":")) > 1) and row['Откуда идет'].split(":")[0].strip() not in connectors: # Если этого разьема еще нет в списке и он содержит номер контакта указанный через :
            connectors[row['Откуда идет'].split(":")[0].strip()] = 0
        elif row['Откуда идет'].split(":")[0].strip() not in connectors and row['Откуда идет'].split(":")[0].strip() != "Откуда идет": # Если этого разьема еще нет в списке и у него не указан контакт
            connectors[row['Откуда идет'].split(":")[0].strip()] = 1
        
        # Поиск всех разьемов в столбце "Куда поступает"
        if (len(row['Куда поступает'].split(":")) > 1) and row['Куда поступает'].split(":")[0].strip() not in connectors: # Если этого разьема еще нет в списке и он содержит номер контакта указанный через :
            connectors[row['Куда поступает'].split(":")[0].strip()] = 0
        elif row['Куда поступает'].split(":")[0].strip() not in connectors and row['Куда поступает'].split(":")[0].strip() != "Куда поступает": # Если этого разьема еще нет в списке и у него не указан контакт
            connectors[row['Куда поступает'].split(":")[0].strip()] = 1

        if row['Куда поступает'].split(":")[0].strip() not in connectors or row['Откуда идет'].split(":")[0].strip() not in connectors:
            continue

        from_pin = row['Откуда идет'].replace(' ', '') if connectors[row['Откуда идет'].split(":")[0].strip()] == 0 else row['Откуда идет'].replace(' ', '') + ":1"
        to_pin = row['Куда поступает'].replace(' ', '') if connectors[row['Куда поступает'].split(":")[0].strip()] == 0 else row['Куда поступает'].replace(' ', '') + ":1"
        
        connections.append([from_pin , to_pin, row['Данные провода'], row['Очередь раскладки']])

    for e in connectors:
        connectors[e] = []

    return connections, connectors

def delete_identical(connections_df):
    #connections_identical_df = connections_df[connections_df['Куда поступает'].apply(lambda x: x.split(":")[0].strip()) == connections_df['Откуда идет'].apply(lambda x: x.split(":")[0].strip())]
    #print("Перемычки", len(connections_identical_df))
    #connections_identical_df.to_excel("small_перемычки.xlsx")
    connections_df = connections_df[connections_df['Куда поступает'].apply(lambda x: x.split(":")[0].strip()) != connections_df['Откуда идет'].apply(lambda x: x.split(":")[0].strip())]
    return connections_df
    

def get_pin_quantity(connections, connectors):
    for i in range(len(connections)):
        from_buf = connections[i][0].split(":")
        to_buf = connections[i][1].split(":")

        if len(from_buf) < 2 or len(to_buf) < 2:
            continue

        connectors[from_buf[0]].append(from_buf[1])
        connectors[to_buf[0]].append(to_buf[1])

    data_quantity_connectors = []
    for e in connectors:
        data_quantity_connectors.append([])
        data_quantity_connectors[-1].append(e)
        data_quantity_connectors[-1].append(str(sorted(connectors[e])).strip("]").strip("["))
        data_quantity_connectors[-1].append(len(set(connectors[e])))
        data_quantity_connectors[-1].append(len(connectors[e]))

    
    return data_quantity_connectors

def grouping(connections):
    groups = []

    # Группировка по электрическим связям
    while len(connections) != 0: 
        groups.append([connections.pop(0)])
        flag = 0
        while flag == 0:
            break_flag = 0
            for e in groups[-1]:
                from_1 = e[0].strip()
                to_1 = e[1].strip()
                for i in range(len(connections)):
                    from_2 = connections[i][0].strip()
                    to_2 = connections[i][1].strip()
                    if from_1 == from_2 or from_1 == to_2 or to_1 == from_2 or to_1 == to_2:
                        groups[-1].append(connections.pop(i))
                        break_flag = 1
                        break
                if break_flag:
                    break
            if break_flag == 0:
                flag = 1
    return groups

# генерация таблицы соединений если замена контактов не нужна
def generate_connections(groups):
    data_ = []
    for i in range(len(groups)):
        for k in range(len(groups[i])):
            groups[i][k] = list(groups[i][k])
            groups[i][k].insert(0, str(i+1) + '.' + str(k+1))

            data_.append(groups[i][k])
    return data_
    


# Замена номеров контактов на уникальные и создание таблицы сопоставления реальных номеров с новыми номерами
def replace_pin(groups):
    data_ = []
    replace_pins = {}
    for i in range(len(groups)):
        for k in range(len(groups[i])):
            groups[i][k] = list(groups[i][k])
            groups[i][k].insert(0, str(i+1) + '.' + str(k+1))

            
            if groups[i][k][1].split(":")[0] not in replace_pins:
                replace_pins[groups[i][k][1].split(":")[0]] = []
            replace_pins[groups[i][k][1].split(":")[0]].append((groups[i][k][1].split(":")[1], str(len(replace_pins[groups[i][k][1].split(":")[0]]) + 1), ))
            groups[i][k][1] = groups[i][k][1].split(":")[0] + ":" + str(len(replace_pins[groups[i][k][1].split(":")[0]]))

            if groups[i][k][2].split(":")[0] not in replace_pins:
                replace_pins[groups[i][k][2].split(":")[0]] = []
            replace_pins[groups[i][k][2].split(":")[0]].append((groups[i][k][2].split(":")[1], str(len(replace_pins[groups[i][k][2].split(":")[0]]) + 1), ))
            groups[i][k][2] = groups[i][k][2].split(":")[0] + ":" + str(len(replace_pins[groups[i][k][2].split(":")[0]]))

            groups[i][k][1] = groups[i][k][1].replace("*", "").strip()
            groups[i][k][2] = groups[i][k][2].replace("*", "").strip()  
            data_.append(groups[i][k])
    
    # Замена номеров контактов

    replace_pins_data = []
    for e in replace_pins:
        for el in replace_pins[e]:
            replace_pins_data.append([e, el[0], el[1]])

    
    return data_, replace_pins_data, replace_pins

    

def generate_connectors_image(replace_pins, write_dir: str):
    images = {}

    connectors_offset_x = 100
    connectors_offset_y = 100

    connectors_grid_x = 70
    connectors_grid_y = 70

    # Создать папку для сохранения разьемов, если ее до это не было
    if not os.path.exists(write_dir):
        os.mkdir(write_dir)

    font = ImageFont.truetype("Arial/arialmt.ttf", 20)
    for connector in replace_pins:
        connector_size = int(len(replace_pins[connector]) ** (0.5)) + 1
        connector_size = 11
        image_width = connectors_grid_x * (connector_size - 1) + connectors_offset_x * 2
        image_height = connectors_grid_y * (connector_size - 1) + connectors_offset_y * 2
        images[connector] = Image.new('RGB', (image_width, image_height), (255, 255, 255))
        draw = ImageDraw.Draw(images[connector])

        for i in range(connector_size ** 2):
            x = int(((i % connector_size) * connectors_grid_x) + connectors_offset_x)
            y = int(((i // connector_size) * connectors_grid_y) + connectors_offset_y)
            draw.ellipse((x - 30, y - 30, x + 30, y + 30), outline=(0, 0, 0), width=1)
            
            if i < len(replace_pins[connector]):
                draw.ellipse((x - 32, y - 32, x + 32, y + 32), outline=(0, 255, 0), width=1)

        draw.text((10, 10), connector, font=font, fill=(0, 0, 0))
        for i in range(len(replace_pins[connector])):
            x = int(((i % connector_size) * connectors_grid_x) + connectors_offset_x)
            y = int(((i // connector_size) * connectors_grid_y) + connectors_offset_y)
            draw.text((x, y), replace_pins[connector][i][0], font=font, fill=(0, 0, 0))
            draw.text((x, y - 20), replace_pins[connector][i][1], font=font, fill=(0, 0, 255))

        images[connector].save(f'{write_dir}/{connector}.jpg')

def get_segments_from_svg(path, color):
    lines_ = SVG_harness_parse.parse(path)

    color = tuple(color)

    res_lines = []
    points_labels_ = {}
    for line in lines_:
        if line["color"] == color:
            res_lines.append([line["start"][0], line["start"][1], line["end"][0], line["end"][1]])

            if (line["start"][0], line["start"][1]) in points_labels_:
                points_labels_[(line["start"][0], line["start"][1])] += 1
            else:
                points_labels_[(line["start"][0], line["start"][1])] = 1

            if (line["end"][0], line["end"][1]) in points_labels_:
                points_labels_[(line["end"][0], line["end"][1])] += 1
            else:
                points_labels_[(line["end"][0], line["end"][1])] = 1

    return res_lines, points_labels_

def get_segments_from_pdf(pdf_path: str, color_line):
    pdf = open(pdf_path, "rb").read()
    stream = re.compile(b'.*?FlateDecode.*?stream(.*?)endstream', re.S)

    data = ""
    for s in re.findall(stream,pdf):
        s = s.strip(b'\r\n')
        try:
            data = zlib.decompress(s).decode('UTF-8')
        except:
            pass

    data = data.split("\n")
    cur_color = ()
    last_point = 0
    lines = []
    points_labels_ = {}
    for e in data:
        if len(e) > 2:
            if e[-2:] == "RG":
                cur_color = e[:-3].split()
                for i in range(len(cur_color)):
                    cur_color[i] = int(float(cur_color[i]) * 255)
            if e[-1] == "m":
                last_point = e[:-2].split()
            if e[-1] == "l":
                if cur_color == color_line:
                    data_ = last_point + e[:-2].split()
                    if len(data_) == 4 and (data_[0] != data_[2] or data_[1] != data_[3]):
                        lines.append(data_)
                        if (data_[0], data_[1]) in points_labels_:
                            points_labels_[(data_[0], data_[1])] += 1
                        else:
                            points_labels_[(data_[0], data_[1])] = 1

                        if (data_[2], data_[3]) in points_labels_:
                            points_labels_[(data_[2], data_[3])] += 1
                        else:
                            points_labels_[(data_[2], data_[3])] = 1
                    last_point = e[:-2].split()
    
    return lines, points_labels_

def get_segments_from_file(path: str, color_line, scale_coordinates: float, offset_x: int, offset_y: int, convert_y: bool, file_type = "PDF"):
    if file_type == "PDF" or file_type == "pdf":
       lines, points_labels_ = get_segments_from_pdf(path, color_line)
    elif file_type == "SVG" or file_type == "svg":
        lines, points_labels_ = get_segments_from_svg(path, color_line)
    else: # Если не совпадает, выполнить pdf
        lines, points_labels_ = get_segments_from_pdf(path, color_line) 


    counter = 1

    # Поиск разьемов 
    unique_points = []
    for e in points_labels_:
        if points_labels_[e] == 1:
            unique_points.append((f"T{counter}", float(e[0]), float(e[1]),))
            counter += 1


    lines = [[float(e) for e in line] for line in lines]

    for point in unique_points[:]:
        for i, line in enumerate(lines):
            flag = False
            if line[2] - line[0] == 0 or line[3] - line[1] == 0:
                if (((point[1] - line[0]) == (line[2] - line[0]) and (line[2] - line[0]) == 0) \
                    or ((point[2] - line[1]) == (line[3] - line[1]) and (line[3] - line[1]) == 0))\
                    and (point[1] >= min(line[0], line[2])) and (point[1] <= max(line[0], line[2])) \
                    and (point[2] >= min(line[1], line[3])) and (point[2] <= max(line[1], line[3])):

                    flag = True
            
            elif ((point[1] - line[0])/(line[2] - line[0]) == (point[2] - line[1])/(line[3] - line[1])) \
                and (point[1] >= min(line[0], line[2])) and (point[1] <= max(line[0], line[2])) \
                and (point[2] >= min(line[1], line[3])) and (point[2] <= max(line[1], line[3])):
                
                flag = True


            if flag and (point[1], point[2]) != (line[0], line[1]) and (point[1], point[2]) != (line[2], line[3]):
                lines.append([lines[i][0], lines[i][1], point[1], point[2]])
                lines[i][0] = point[1]
                lines[i][1] = point[2]
                unique_points.remove(point)
                break

    

    # # #
    # Пересчет координат для сегментов
    # # #

    segments_df = pd.DataFrame(lines, columns=['start_X ', 'start_Y ', 'end_X ', 'end_Y '])

    convert_dict = {'start_X ': float,
                'start_Y ': float,
                'end_X ': float,
                'end_Y ': float
                }
 
    segments_df = segments_df.astype(convert_dict)

    # Масштабирование
    segments_df["start_X "] = (segments_df["start_X "]) * scale_coordinates
    segments_df["end_X "] = (segments_df["end_X "]) * scale_coordinates
    segments_df["start_Y "] = (segments_df["start_Y "]) * scale_coordinates
    segments_df["end_Y "] = (segments_df["end_Y "]) * scale_coordinates

    # Инвертация оси Y
    if convert_y:
        segments_df["start_Y "] = -segments_df["start_Y "]
        segments_df["end_Y "] = -segments_df["end_Y "]

    # Пересчет координат
    min_coordinates = segments_df.min()
    min_coordinates = (min(min_coordinates["start_X "],min_coordinates["end_X "]), min(min_coordinates["start_Y "],min_coordinates["end_Y "]))
    total_offsets = [offset_x - min_coordinates[0], offset_y - min_coordinates[1]]

    segments_df["start_X "] = (segments_df["start_X "]) + total_offsets[0]
    segments_df["end_X "] = (segments_df["end_X "]) + total_offsets[0]
    segments_df["start_Y "] = (segments_df["start_Y "]) + total_offsets[1]
    segments_df["end_Y "] = (segments_df["end_Y "]) + total_offsets[1]


    # # #
    # Пересчет координат для уникальных точек
    # # #

    df_unique_point = pd.DataFrame(unique_points, columns=['Name ', 'X ', 'Y '])
    df_unique_point = df_unique_point.apply(lambda x: x.replace({",": "."}, regex=True))

    convert_dict = {'X ': float,
                    'Y ': float,
                    }
    
    df_unique_point = df_unique_point.astype(convert_dict)

    # Масштабирование
    df_unique_point["X "] = df_unique_point["X "] * scale_coordinates
    df_unique_point["Y "] = df_unique_point["Y "] * scale_coordinates

    # Инвертируем координату Y
    if convert_y:
        df_unique_point["Y "] = -df_unique_point["Y "]

    # Пересчитываем координату
    df_unique_point["X "] = df_unique_point["X "] + total_offsets[0]
    df_unique_point["Y "] = df_unique_point["Y "] + total_offsets[1]



    # Временнное (генерация картинки с размерами)
    #generate_img = False
    #if generate_img:
    #    img = np.full((2000, 2000, 3), 255, dtype=np.uint8)
    #    for index, row in segments_df.iterrows():
    #        cv2.line(img, (int(row["start_X "]),int(row["start_Y "])),(int(row["end_X "]),int(row["end_Y "])),(0,0,0),2)
    #        length =  max(abs(row["start_X "]-int(row["end_X "])), abs(row["start_Y "]-int(row["end_Y "])))
    #        x_ = (row["start_X "]+row["end_X "]) / 2
    #        y_ = (row["start_Y "]+row["end_Y "]) / 2
    #        cv2.putText(img, str(round(length, 3)), (int(x_),int(y_)), fontFace=cv2.FONT_HERSHEY_SIMPLEX, fontScale = 0.5, color = (0, 255, 30), thickness = 1)
    #    cv2.imwrite("009_length.jpg", img)


    return segments_df, df_unique_point


# Чтение и инициализация разьемов
def read_connectors(df_unique_points, replace_name_path: str, flag_replace_name: bool):
    df_connectors = df_unique_points

    if flag_replace_name:
        df_replace_name = pd.read_excel(replace_name_path)
        replace_names = {}
        for index, row in df_replace_name.iterrows():
            replace_names[row["old"]] = row["new"]

        df_connectors["Name "] = df_connectors["Name "].replace(replace_names)

    else:
        replace_name = []
        for index, row in df_connectors.iterrows():
            replace_name.append([row["Name "], '', ''])
        replace_name_df = pd.DataFrame(replace_name, columns=['old', 'new', 'type'])
        replace_name_df.to_excel(replace_name_path)

    return df_connectors


def create_points(segments_df, df_connectors, rounding_to, max_offset_label):
    points_ = {}

    # Подсчет повторяемости точек
    for index, row in segments_df.iterrows():
        row = row.to_dict()
        if (row["start_X "], row["start_Y "],) in points_:
            points_[(row["start_X "], row["start_Y "],)] += 1
        else:
            points_[(row["start_X "], row["start_Y "],)] = 1

        if (row["end_X "], row["end_Y "],) in points_:
            points_[(row["end_X "], row["end_Y "],)] += 1
        else:
            points_[(row["end_X "], row["end_Y "],)] = 1

    points = [] 

    # Если точка повторяется всего 1 раз, то это точка завершения
    for point in points_:
        points.append(Point(point[0], point[1], 3 if points_[point] == 1 else 0))


    label_points = []
    connector_indexes = {} # Индекс коннектора по названию
    for index, row in df_connectors.iterrows():
        label_points.append(Point(row["X "], row["Y "], 0, row["Name "].split(" ")[0]))
    
    # Поиск ближайших точек к Label (* Сейчас все точки с типом 3 заменятся на тип 1)
    for label_point in label_points:
        min_distance = (max_offset_label, -1,)
        for i in range(len(points)):
            dist = points[i].get_distance(label_point)
            if dist < min_distance[0]:
                min_distance = (dist, i,) # (Дистанция, индекс точки)
        if min_distance[1] != -1 and min_distance[0] < max_offset_label:
            points[min_distance[1]].set_status(1) # Установка в качестве точки распушения
            points[min_distance[1]].set_name(label_point.name)
            connector_indexes[label_point.name.split(" ")[0]] = min_distance[1]


    # Все точки, у которых тип не задан — промежуточные
    # Округление координат точек
    count = 0
    for point in points:
        point.x = int(round(point.x, rounding_to))
        point.y = int(round(point.y, rounding_to))

        if point.status == 0:
            point.set_status(2) # Установка в качестве промежуточной точки жгута

        #print(count, point.x, point.y, point.status)
        count += 1
    
    return points, connector_indexes

def init_segments(points, segments_df, rounding_to: int):
    segments = []
    for index, row in segments_df.iterrows():
        point_index_start = -1
        point_index_end = -1
        for i in range(len(points)):
            if int(round(row["start_X "], rounding_to)) == points[i].x and int(round(row["start_Y "], rounding_to)) == points[i].y:
                point_index_start = i
            if int(round(row["end_X "], rounding_to)) == points[i].x and int(round(row["end_Y "], rounding_to)) == points[i].y:
                point_index_end = i
        if point_index_start == -1 and point_index_end == -1:
            print("Точки для сегмента не найдены", row)
        elif(point_index_start == point_index_end):
            print("Точка начала сегмента совпадает с началом точки конца")
        else:
            segments.append((point_index_start, point_index_end))

    #print(segments)
    
    return segments


def add_long_wire_to_harness(points, segments, connector_indexes, max_length_wire: float):
    segments_without_case = [] # Список с сегментами без оплетки
    for i in range(len(points)): # Перебираем все точки
        if points[i].status == 1: # Если точка является "точкой распушения"
            temp_harness_seg_ = []
            temp_wire_seg_ = []
            max_length_wire_ = max_length_wire #
            
            for seg in segments: # Перебираем все сегменты
                if i in seg and points[seg[1]].status == 3: # Если первая точка сегмента - "точка распушения", а вторая точка - "Конец провода" 
                    max_length_wire_ = points[seg[1]].get_distance(points[seg[0]]) if points[seg[1]].get_distance(points[seg[0]]) > max_length_wire_ else max_length_wire_ # Проверка длины провода, если больше максимальной, то записывается масимальная длина
                    temp_wire_seg_.append(seg)
                elif points[seg[0]].status == 3 and i in seg: # Если первая точка сегмента - "Конец провода", а вторая точка - "Точка распушения"
                    max_length_wire_ = points[seg[1]].get_distance(points[seg[0]]) if points[seg[1]].get_distance(points[seg[0]]) > max_length_wire_ else max_length_wire_  # Проверка длины провода, если больше максимальной, то записывается масимальная длина
                    temp_wire_seg_.append(seg)
                elif i in seg: # Если одна из точек сегмента "Точка распушения", а другая не "Конец провода" -> Значит этот сегмент принадлежит жгуту
                    temp_harness_seg_.append(seg)
                # print(max_length_wire_)
            if max_length_wire_ > max_length_wire:
                harness_length = max_length_wire_ - max_length_wire # Длина, на которую надо увеличить жгут
                
                point_0 = i # Точка распушения
                point_1 = temp_harness_seg_[0][1] if temp_harness_seg_[0][0] == i else temp_harness_seg_[0][0] # Вторая точка

                dy = points[point_0].y - points[point_1].y
                dx = points[point_0].x - points[point_1].x

                sign_dy = 1 if dy >= 0 else -1
                sign_dx = 1 if dx >= 0 else -1

                k = dx/dy if dy != 0 else 0

                dy_new = (harness_length**(2)/(1 + (k)**(2)))**(0.5)
                dx_new = dy_new * abs(k)

                if dy == 0:
                    dy_new, dx_new = dx_new, dy_new
                
                dy_new *= sign_dy
                dx_new *= sign_dx

                y_new = points[point_0].y + dy_new
                x_new = points[point_0].x + dx_new

                points.append(Point(int(x_new), int(y_new), status=4))
                new_point_index = len(points) - 1

                connector_indexes[points[i].name] = new_point_index
                points[new_point_index].name = points[i].name
                points[i].name = ""

                segments.append((new_point_index, i,))
                segments_without_case.append((new_point_index, i,))


                for k in range(len(segments)):
                    if segments[k] in temp_wire_seg_:
                        ind_temp = segments[k][0] if segments[k][1] == i else segments[k][1]
                        segments[k] = (ind_temp, new_point_index,)
    
    return points, segments, connector_indexes, segments_without_case

def create_graph(segments, points):
    main_segments = [] # Сегменты, которые являются составляющими жгута
    for seg in segments:
        if points[seg[0]].status in (1, 4, 2) and points[seg[1]].status in (1, 4, 2):
            main_segments.append(seg)
    
    G = nx.Graph()

    for seg in main_segments:
        G.add_edge(seg[0], seg[1], weight = points[seg[0]].get_distance(points[seg[1]])) 
    shortest_paths = dict(nx.shortest_path(G, weight='weight')) # Получение короткого пути

    return shortest_paths, G

def add_subconnectors(connections, group_connectors_flag: bool, group_connectors_separator: bool, group_connectors_path: str):
    # Получение информации о разъемах, которые надо сгрупировать
    group_connectors_list = []
    connections_with_subconn = []
    if group_connectors_flag and os.path.isfile(group_connectors_path):
        group_connectors_df = pd.read_excel(group_connectors_path)
        group_connectors_list = group_connectors_df["Название разъема"].to_list()
    
    for i, (index, from_, to_, wire, layer) in enumerate(connections):
        temp_ = []
        (conn_from, pin_from) = from_.split(":")
        (conn_to, pin_to) = to_.split(":")
        if conn_from.split(group_connectors_separator)[0] in group_connectors_list:
            conn_from_ = conn_from.split(group_connectors_separator)[0]
            subconn_from_ = "_".join(conn_from.split(group_connectors_separator)[1:])
        else:
            conn_from_ = conn_from
            subconn_from_ = ""
        if conn_to.split(group_connectors_separator)[0] in group_connectors_list:
            conn_to_ = conn_to.split(group_connectors_separator)[0]
            subconn_to_ = "_".join(conn_to.split(group_connectors_separator)[1:])
        else:
            conn_to_ = conn_to
            subconn_to_ = ""

        connections_with_subconn.append([index, f'{conn_from_}:{pin_from}', subconn_from_, f'{conn_to_}:{pin_to}', subconn_to_, wire, layer])

    return connections_with_subconn

def generate_harness_image(segments, points, image_save_path: str):
    img_size = (2000, 2000)
    img = Image.new("RGB", img_size, "white")
    draw = ImageDraw.Draw(img)
    scale_image = 2

    # Попытка загрузить шрифт, иначе используем шрифт по умолчанию
    try:
        font = ImageFont.truetype("arial.ttf", 10)
    except IOError:
        font = ImageFont.load_default()
    
    # Рисуем линии (отрезки)
    for seg in segments:
        draw.line([
            (points[seg[0]].x * scale_image, points[seg[0]].y * scale_image),
            (points[seg[1]].x * scale_image, points[seg[1]].y * scale_image)
        ], fill="black", width=2)

        text_position = ((points[seg[0]].x + points[seg[1]].x) / 2 * scale_image, (points[seg[0]].y + points[seg[1]].y) / 2 * scale_image)
        len = ((points[seg[0]].x - points[seg[1]].x)**2 + (points[seg[0]].y - points[seg[1]].y)**2)**(0.5)

        #draw.text(text_position, str(round(len, 0)), fill=(255, 0, 30), font=font)

    
    # Рисуем точки и подписи
    for count, point in enumerate(points):
        draw.ellipse(
            [(point.x  * scale_image - 2, point.y * scale_image - 2), (point.x * scale_image + 2, point.y * scale_image + 2)],
            fill="red", outline="red"
        )
        draw.text((point.x * scale_image + 5, point.y * scale_image + 5), point.name + " " + str(count), fill=(255, 0, 30), font=font)
    
    # Сохраняем изображение
    img.save(image_save_path)


def get_wires_name(connections_df, wire_names_path: str):
    wire_names = {}

    if os.path.isfile(wire_names_path):
        wire_names_df = pd.read_excel(wire_names_path)
        for index, row in wire_names_df.iterrows():
            wire_names[row['Обозначение'].strip()] = {"Название": row['Название'], "Диаметр": row['Диаметр'], "TU": row['TU'],}
    else:
        for e in connections_df["Данные провода"].unique():
            wire_names[e] = {"Название": e, "Диаметр": "0", "TU": "",}
            wire_names[e.strip()] = {"Название": e.strip(), "Диаметр": "0", "TU": "",}
    
    return wire_names

def generate_json(wire_names, connections_df, graph: nx.Graph, shortest_paths, connector_indexes, points,
                   segments_without_case, flag_add_long_wire_to_harness: bool, add_first_and_last_points: bool,
                   replace_name_path: str, json_save_path: str, group_connectors_flag: bool, add_not_solder_field: bool,
                   min_length_wire_jumper_to_body_harness):
    

    # Для перемычек
    # Подсчитываем количество раз которое точка используется в маршрутах (от разъема до)
    quantity_points = {}
    for point_from in connector_indexes:
        for point_to in connector_indexes:
            for point in shortest_paths[connector_indexes[point_from]][connector_indexes[point_to]]:
                if points[point].status != 2:
                    continue
                if point not in quantity_points:
                    quantity_points[point] = 0
                else:
                    quantity_points[point] += 1

    
    quantity_points = sorted(quantity_points.items(), key=lambda x:x[1], reverse=True)
    # ---- #

    paths = []
    wire_count = 0
    for index, row in connections_df.iterrows():
        temp_ = {}

        wire_name = row["Данные провода"].strip()
        from_ = row["Откуда идет"].split(":")
        to_ = row["Куда поступает"].split(":")
        layer = int(row["Очередь раскладки"]) # TODO: Проверка на то, int или нет


        # В названии не было : (без указания контакта)
        if len(from_) < 2 or len(to_) < 2:
            continue
        
        

        
        # Если есть разделения на подразъемы — ищем подразъемы
        if group_connectors_flag:
            if row["Подразъем(откуда)"] != "":
                temp_["from"] = {"connector": from_[0], "subconnector": row["Подразъем(откуда)"], "pin": from_[1]}
            else:
                temp_["from"] = {"connector": from_[0], "pin": from_[1]}

            if row["Подразъем(куда)"] != "":
                temp_["to"] = {"connector": to_[0], "subconnector": row["Подразъем(куда)"], "pin": to_[1]}
            else:
                temp_["to"] = {"connector": to_[0], "pin": to_[1]}
        else:
            temp_["from"] = {"connector": from_[0], "pin": from_[1]}
            temp_["to"] = {"connector": to_[0], "pin": to_[1]}

        if add_not_solder_field:
            if temp_["from"]["pin"][-1] == "*":
                temp_["from"]["notsolder"] = True
            if temp_["to"]["pin"][-1] == "*":
                temp_["to"]["notsolder"] = True
        
        # Убираем звездочки, обозначающие "не паять", после того как мы их обработали
        temp_["from"]["pin"] = temp_["from"]["pin"].replace("*", "")
        temp_["to"]["pin"] = temp_["to"]["pin"].replace("*", "")

        temp_["wire_id"] = str(wire_count)
        temp_["cable"] = {"diameter": str(float(wire_names[wire_name]["Диаметр"])), "TU": wire_names[wire_name]["TU"], "name": wire_names[wire_name]["Название"]}

        temp_["layer"] = layer

        temp_["points"] = []

        # Перемычка
        
        if to_[0] == from_[0]:
            try:
                temp_["jumper"] = True
                jumper_point = 0
                for point, quantity in quantity_points:
                    #print(connector_indexes[from_[0]], point, nx.shortest_path_length(graph, connector_indexes[from_[0]], point, weight="weight"))
                    if nx.shortest_path_length(graph, connector_indexes[from_[0]], point, weight="weight") > min_length_wire_jumper_to_body_harness/2:
                        for point_ in shortest_paths[connector_indexes[from_[0]]][point]:
                            if nx.shortest_path_length(graph, connector_indexes[from_[0]], point_, weight="weight") > min_length_wire_jumper_to_body_harness/2:
                                jumper_point = point_    
                                break
                    
                    if jumper_point != 0:
                        break

                for i in range(len(shortest_paths[connector_indexes[from_[0]]][jumper_point])):
                    cur_point = shortest_paths[connector_indexes[from_[0]]][jumper_point][i]
                    temp_["points"].append({"x": str(float(points[cur_point].x)), "y": str(float(points[cur_point].y))})
                
                # Ставим на точке метку, что вокруг этой стойки перемычка
                temp_["points"][-1]["jumper"] = True
                # Идем обратно
                temp_["points"] = temp_["points"] + temp_["points"][-2::-1]
            except:
                print("not key (jumper)", from_[0], to_[0])
                continue
        # Не перемычка
        else:
            try:
                for i in range(len(shortest_paths[connector_indexes[from_[0]]][connector_indexes[to_[0]]])):
                    cur_point = shortest_paths[connector_indexes[from_[0]]][connector_indexes[to_[0]]][i]

                    next_point = shortest_paths[connector_indexes[from_[0]]][connector_indexes[to_[0]]][i+1] if i+1 != len(shortest_paths[connector_indexes[from_[0]]][connector_indexes[to_[0]]]) else -1

                    temp_["points"].append({"x": str(float(points[cur_point].x)), "y": str(float(points[cur_point].y))})

                    if flag_add_long_wire_to_harness:
                        temp_["points"][-1]["without_case"] = True if next_point != -1 and ((cur_point, next_point,) in segments_without_case or (next_point, cur_point,) in segments_without_case) else False
            except:
                print("not key", from_[0], to_[0])
                continue

        if add_first_and_last_points:
            temp_["points"].insert(0, temp_["points"][0])
            temp_["points"].insert(-1, temp_["points"][-1])


        wire_count += 1
        paths.append(temp_)

    # Добавление информации о разьмах
    connectors = {}

    connectors_df = pd.read_excel(replace_name_path)
    for index, row in connectors_df.iterrows():
        connectors[row["new"]] = {"type": row["type"]}
    result_json = {"paths": paths, "wires_to_pins": connectors}

    # Сохранение json
    with open(json_save_path, 'w', encoding='utf-8') as f:
        json.dump(result_json, f, ensure_ascii=False, indent=4)
