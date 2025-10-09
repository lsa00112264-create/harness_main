import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter
import json
import drawsvg as draw
import os

class PinsPlacment:
    def generate_json(excel_path="test.xlsx", save_path_folder="svg/", name_project=""):
        start_x = 6.5
        start_y = 16.5
        wb = load_workbook(excel_path)

        connectors = {}
        unique_connectors = set()

        for sheet in wb.sheetnames:
            if sheet == "Главная страница":
                continue
            
            ws_ = wb[sheet]

            pins_size = (int(ws_['B3'].value), int(ws_['C3'].value))
            unique_connectors.add(pins_size)
            dist = {
                "x": ((pins_size[0] - 1) * 5) + 5,
                "y": ((pins_size[1] - 1) * 5) + 25
            }
            
            size = {
                "width": dist["x"] + 8,
                "height": dist["y"] + 8
            }

            pins = []

            
            connector_name = ws_['B1'].value
            subconnector_name = ws_['B2'].value

            for row in ws_.iter_rows(min_row=5, max_col=4+pins_size[0], max_row=4+pins_size[1]):
                for cell in row[4:]:
                    if not cell.value is None:
                        try:
                            notsolder_flag = True if "*" in cell.value else False
                        except:
                            notsolder_flag = False
                        pins.append({
                            "pin": int(str(cell.value).replace("*", "")),
                            "x": (cell.column - 5) * 5 + start_x,
                            "y": -((cell.row - 5) * 5 + start_y),
                        })

                        if notsolder_flag:
                            pins[-1]["notsolder"] = True

                        if not subconnector_name is None:
                            pins[-1]["subconnector"] = str(subconnector_name)
                            
            

            if connector_name not in connectors:
                connectors[connector_name] = {
                    "name": connector_name,
                    "dist": dist,
                    "size": size,
                    "pins": pins,
                    "pins_q": pins_size
                }
            else:
                connectors[connector_name]["pins"] += pins

        for connector in connectors:
            q_x, q_y = connectors[connector]["pins_q"]
            connectors[connector].pop("pins_q")
            name = f'IM{q_x*q_y}({q_x}x{q_y})_{connector}_{name_project}'
            connectors[connector]["name"] = name
            with open(f"{save_path_folder}{name}.json", 'w', encoding='utf-8') as f:
                json.dump(connectors[connector], f, ensure_ascii=False, indent=4)

        ### Генерация SVG имитаторов

        

        # Отступ первого отверстия от левого верхнего угла
        a = 6.5 # По горизонтали
        b = 16.5 # По вертикали

        g = 5 # Шаг между отверстиями

        for q_x, q_y in unique_connectors:
            # Количество контактов
            p_w = q_x # Ширина
            p_h = q_y # Высота
            
            # Размеры крепления к плазу
            w2 = ((q_x - 1) * 5) + 5 # Ширина
            h2 = ((q_y - 1) * 5) + 25 # Высота

            # Внешние габаритные размеры
            w = w2 + 8 # Ширина
            h = h2 + 8 # Высота

            data = PinsPlacment.create_json(p_w,
                                    p_h,
                                    w,
                                    h,
                                    w2,
                                    h2,
                                    a,
                                    b,
                                    g)
            
            PinsPlacment.draw_svg(data, f'{save_path_folder}IM{q_x*q_y}({q_x}x{q_y}).svg')

    def pins_from_connetions(connections_df: pd.DataFrame, save_path=""):
        connections_df = connections_df.fillna('')
        connector_pins = {}
        for index, row in connections_df.iterrows():
            from_connector, from_pin = row["Откуда идет"].split(":")
            to_connector, to_pin = row["Куда поступает"].split(":")

            from_subconnector = row["Подразъем(откуда)"] if "Подразъем(откуда)" in connections_df else ""
            to_subconnector = row["Подразъем(куда)"] if "Подразъем(куда)" in connections_df else ""

            if from_connector not in connector_pins:
                connector_pins[from_connector] = {}
            if from_subconnector not in connector_pins[from_connector]:
                connector_pins[from_connector][from_subconnector] = []

            if to_connector not in connector_pins:
                connector_pins[to_connector] = {}
            if to_subconnector not in connector_pins[to_connector]:
                connector_pins[to_connector][to_subconnector] = []

            connector_pins[from_connector][from_subconnector].append(from_pin)
            connector_pins[to_connector][to_subconnector].append(to_pin)
        
        #print(connector_pins)

        
        #PinsPlacment.create_svg()
        PinsPlacment.create_pins_connections_placment(connector_pins, save_path)

    def create_pins_connections_placment(connector_pins, save_path=""):
        max_cols = 30
        max_rows = 30

        wb = Workbook()
        ws = wb.active
        ws.title = "Главная страница"
        for connector in connector_pins:
            for subconnector in connector_pins[connector]:
                connector_name = f"{connector}_{subconnector}" if subconnector != "" else f"{connector}"
                ws_ = wb.create_sheet(connector_name)

                ws_.cell(row=1, column=1, value="Название разъема")
                ws_.cell(row=2, column=1, value="Название подразъема")
                ws_.cell(row=3, column=1, value="Количество контактов")

                ws_.column_dimensions[get_column_letter(1)].width = 23
                ws_.column_dimensions[get_column_letter(2)].width = 10
                ws_.column_dimensions[get_column_letter(3)].width = 10


                ws_.cell(row=1, column=2, value=connector)
                ws_.cell(row=2, column=2, value=subconnector)
                ws_.cell(row=3, column=2, value=12)
                ws_.cell(row=3, column=3, value=10)

                ws_.column_dimensions[get_column_letter(4)].width = 4
                for col_ind in range(0, max_cols):
                    ws_.cell(row=4, column=5+col_ind, value=col_ind+1)
                    ws_.column_dimensions[get_column_letter(5+col_ind)].width = 4

                ws_.row_dimensions[4].height = 18
                for row_ind in range(0, max_rows):
                    ws_.cell(row=5+row_ind, column=4, value=row_ind+1)
                    ws_.row_dimensions[5+row_ind].height = 18

                ws_.cell(row=1, column=5+max_cols+1, value="Список контактов")
                for i, pin in enumerate(connector_pins[connector][subconnector]):
                    ws_.cell(row=3+i, column=5+max_cols+1, value=pin)
        
        


        wb.save(save_path)

    def draw_svg(data, save_path=""):
        radius = 1

        padding = (0, 0)
        line_width = 1
        border_radius = 2

        all_pins = data["pins"]

        size = (data["size"]["width"], data["size"]["height"])
        mount_size = (data["dist"]["x"], data["dist"]["y"])

        d = draw.Drawing(f'{size[0]+padding[0]*2}', f'{size[1]+padding[1]*2}', origin=(0, 0))
        holes_g = draw.Group(id="holes", stroke='#000')
        text_g = draw.Group(id="text", fill="#000")
        outline_g = draw.Group(id="outline", stroke='#000')

        for pin in all_pins:
            holes_g.append(draw.Circle(pin["x"]+padding[0], -pin["y"]+padding[1], radius, fill='none', stroke_width=line_width))

        # Outline path
        outline_g.append(draw.Rectangle(line_width/2+padding[0], line_width/2+padding[1], size[0]-line_width, size[1]-line_width, rx=border_radius, ry=border_radius, fill="white", stroke_width=line_width))

        # holes_Outline rect
        holes_rect_offset = 3
        outline_g.append(draw.Rectangle(holes_rect_offset+padding[0], -all_pins[0]["y"]-holes_rect_offset+padding[1], size[0]-holes_rect_offset*2, -(all_pins[-1]["y"]-all_pins[0]["y"])+holes_rect_offset*2, fill="white", stroke_width=line_width))

        # mount_holes
        holes_g.append(draw.Circle((size[0]-mount_size[0])/2+padding[0], (size[1]-mount_size[1])/2+padding[1], 1.6, fill='none', stroke_width=line_width))
        holes_g.append(draw.Circle((size[0]+mount_size[0])/2+padding[0], (size[1]-mount_size[1])/2+padding[1], 1.6, fill='none', stroke_width=line_width))
        holes_g.append(draw.Circle((size[0]+mount_size[0])/2+padding[0], (size[1]+mount_size[1])/2+padding[1], 1.6, fill='none', stroke_width=line_width))
        holes_g.append(draw.Circle((size[0]-mount_size[0])/2+padding[0], (size[1]+mount_size[1])/2+padding[1], 1.6, fill='none', stroke_width=line_width))

        # latch_holes
        holes_g.append(draw.Circle(size[0]*0.2+padding[0], 8+padding[1], 1.6, fill='none', stroke_width=line_width))
        holes_g.append(draw.Circle(size[0]*0.2+5+padding[0], 8.7+padding[1], 1.0, fill='none', stroke_width=line_width))

        holes_g.append(draw.Circle(size[0]*0.8-5+padding[0], 8+padding[1], 1.6, fill='none', stroke_width=line_width))
        holes_g.append(draw.Circle(size[0]*0.8+padding[0], 8.7+padding[1], 1.0, fill='none', stroke_width=line_width))

        d.append(outline_g)
        d.append(holes_g)
        d.append(text_g)

        d.save_svg(save_path)

    def create_json(p_w,
                 p_h,
                 w,
                 h,
                 w2,
                 h2,
                 a,
                 b,
                 g):
    
        data = {
            "name": f'IM{p_w*p_h}({p_w}x{p_h})',
            "dist": {
                "x": w2,
                "y": h2
            },
            "size": {
                "width": w,
                "height": h
            },
            "pins": []
        }

        for row_num in range(p_h):
            for col_num in range(p_w):
                data["pins"].append({
                    "pin": row_num*p_w + col_num + 1,
                    "x": col_num*g + a,
                    "y": -(row_num*g + b)
                })

        return data
    

    def draw_pin_placement_svg(json_folder_path, save_folder_path):
        scale = 1
        radius = 1

        offset = (1, 1)

        files = os.listdir(json_folder_path)
        
        for file_name in files:
            if file_name.split(".")[-1] != "json":
                continue
            with open(f'{json_folder_path}/{file_name}', 'r', encoding='utf-8') as f:
                data = json.load(f)


            all_pins = ""
            size = ""

            all_pins = []

            q_x = int((data["dist"]["x"]-5) / 5 + 1)
            q_y = int((data["dist"]["y"]-25) / 5 + 1)

            for y_i in range(q_y):
                for x_i in range(q_x):
                    all_pins.append({
                        "pin": y_i*q_x + x_i + 1,
                        "x": x_i * 5 + 6.5,
                        "y": -(y_i * 5 + 16.5)
                    })


            x_pins = []
            y_pins = []
            # Подсчет количества пинов
            for pin in all_pins:
                x_pins.append(pin["x"])
                y_pins.append(pin["y"])
            qu_x = len(set(x_pins))
            qu_y = len(set(y_pins))

            size = (data["size"]["width"]*scale, data["size"]["height"]*scale)
            first_offset = (4.4-6.5, 6.4-16.5)
            rect_size = (4.4*2+(qu_x-1)*5, 6.4+5.4+(qu_y-1)*5)

            d = draw.Drawing(f'{size[0]}', f'{size[1]}', origin=(0, 0))
            holes_g = draw.Group(id="holes", stroke='blue')
            text_g = draw.Group(id="text", fill="#000")
            outline_g = draw.Group(id="outline", stroke='green')

            # Линия разреза
            if len(data["pins"]) > 0 and "subconnector" in data["pins"][0]:
                text_g.append(draw.Line(offset[0]+4.4, offset[1]+6.4+(qu_y/2-1)*5+radius+0.5, offset[0]+4.4+(qu_x-1)*5, offset[1]+6.4+(qu_y/2-1)*5+radius+0.5, stroke='#000', stroke_width="0.1"))

            for pin in all_pins:
                holes_g.append(draw.Circle(pin["x"]+first_offset[0]+offset[0], -pin["y"]+first_offset[1]+offset[1], radius*scale, fill='none', stroke_width=0.5))
                
            for pin in data["pins"]:
                text = str(pin["pin"])+"*" if "notsolder" in pin and pin["notsolder"] == True else str(pin["pin"])
                text_g.append(draw.Text(text, font_size=2.5, x=pin["x"]+first_offset[0]+offset[0]-1, y=-pin["y"]+first_offset[1]-1.6+offset[1]))
            

            outline_g.append(draw.Lines(offset[0]+3.4, offset[1], offset[0]+rect_size[0], offset[1], offset[0]+rect_size[0], offset[1]+rect_size[1], offset[0], offset[1]+rect_size[1], offset[0], offset[1]+3.4, offset[0]+3.4, offset[1], fill='none'))
            
            if len(data["pins"]) > 0 and "subconnector" in data["pins"][0]:
                text_g.append(draw.Text(str(data["name"].split("_")[1])+"-X1", font_size=2.5, x=offset[0]+3.4, y=offset[1]+2.5))
                text_g.append(draw.Text(str(data["name"].split("_")[1])+"-X2", font_size=2.5, x=offset[0]+3.4, y=-offset[1]+rect_size[1]+0.5))

            else:
                text_g.append(draw.Text(str(data["name"].split("_")[1]), font_size=4, x=offset[0]+3.4, y=-offset[1]+rect_size[1]+0.5))

            d.append(holes_g)
            d.append(text_g)
            d.append(outline_g)

            d.save_svg(f"{save_folder_path}/{ file_name.split('.')[0] }.svg")

            with open(f"{save_folder_path}/{ file_name.split('.')[0] }.svg", 'r', encoding='utf-8') as f:
                data = f.read()

            with open(f"{save_folder_path}/{ file_name.split('.')[0] }.svg", 'w', encoding='utf-8') as f:
                data = data[:data.find("viewBox=")-2] + "mm" + data[data.find("viewBox=")-2:]
                data = data[:data.find("height=")-2] + "mm" + data[data.find("height=")-2:]
                f.write(data)



                    