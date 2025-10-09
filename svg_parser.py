from svgelements import SVG, Line, Path, Group
import webcolors

class SVG_harness_parse:
    def extract_elements(element):
        """
        Рекурсивно извлекает линии и пути из элемента SVG.
        """
        lines, paths = [], []
        
        if isinstance(element, Group):
            for child in element:
                child_lines, child_paths = SVG_harness_parse.extract_elements(child)
                lines.extend(child_lines)
                paths.extend(child_paths)
        elif isinstance(element, Line):
            lines.append(element)
        elif isinstance(element, Path):
            paths.append(element)
        
        return lines, paths
    
    def color_to_rgb(color):
        """
        Преобразует цвет в формат (R, G, B).
        Если цвет не удается преобразовать, возвращает (0, 0, 0).
        """
        if not color:
            return (0, 0, 0)  # Черный по умолчанию
        
        try:
            # Преобразуем именованный цвет или HEX в RGB
            if color.startswith("#"):
                return webcolors.hex_to_rgb(color)
            elif color.startswith("rgb"):
                # Убираем "rgb(" и ")" и разбиваем на компоненты
                components = color.strip("rgba()").split(",")
                return tuple(int(c.strip()) for c in components[:3])
            else:
                return webcolors.name_to_rgb(color)
        except (ValueError, AttributeError):
            return (0, 0, 0)  # В случае ошибки возвращаем черный

    def get_color(element):
        """
        Извлекает цвет обводки (stroke) из элемента.
        Если цвет не найден, возвращает None.
        """
        if hasattr(element, "stroke") and element.stroke is not None:
            return element.stroke
        if hasattr(element, "style") and "stroke:" in element.style:
            return element.style.split("stroke:")[1].split(";")[0].strip()
        return None

    def create_line_dict(segment, color):
        """
        Создает словарь с информацией о линии.
        """
        start = (segment.start.x, segment.start.y)
        end = (segment.end.x, segment.end.y)
        return {"start": start, "end": end, "color": color}

    def parse(file_path):
        # Парсинг SVG-файла
        svg = SVG.parse(file_path)

        # Извлечение линий и путей
        lines, paths = SVG_harness_parse.extract_elements(svg)

        line_dicts = []
        for path in paths:
            path_color = SVG_harness_parse.get_color(path)
            path_color_rgb = SVG_harness_parse.color_to_rgb(path_color) if path_color else (0, 0, 0)
            
            for segment in path:
                if isinstance(segment, Line):
                    segment_color = SVG_harness_parse.get_color(segment)
                    segment_color_rgb = SVG_harness_parse.color_to_rgb(segment_color) if segment_color else path_color_rgb
                    line_dicts.append(SVG_harness_parse.create_line_dict(segment, segment_color_rgb))

        return line_dicts
