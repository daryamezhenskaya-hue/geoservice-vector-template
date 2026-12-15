import numpy as np

NAME = "Места-кандидаты у гостиниц и рестораны-конкуренты"
MAX_HOTEL_M = 500  # Максимальное расстояние до гостиницы.
COMPETITOR_RADIUS_M = 500  # Радиус подсчёта существующих ресторанов.
MAX_CANDIDATES = 10
HOTEL_DISTANCE = "до: фактор 1, км"
COMPETITORS = "ресторанов в радиусе"


def extension(cells, targets, city):
    """Отбирает ячейки у гостиниц и считает рестораны вокруг их центров."""
    if HOTEL_DISTANCE not in cells or "фактор 1: tourism=hotel" not in cells:
        return {"name": NAME, "layer": None, "column": None, "table": None,
                "text": f"{city}. Для отбора нужны данные о гостиницах."}

    eligible = cells[(cells["потенциал"] > 0) & ~cells["вне диапазона"]]
    near_hotel = eligible[eligible[HOTEL_DISTANCE] <= MAX_HOTEL_M / 1000]
    top = near_hotel.nlargest(MAX_CANDIDATES, "потенциал").copy()
    top["до гостиницы, м"] = (top[HOTEL_DISTANCE] * 1000).round().astype(int)
    top[COMPETITORS] = 0

    if len(top) and len(targets):
        utm = cells.estimate_utm_crs()
        centers = top.geometry.to_crs(utm).centroid
        restaurants = targets.geometry.to_crs(utm)
        candidate_ids, _ = restaurants.sindex.query(
            centers, predicate="dwithin", distance=COMPETITOR_RADIUS_M
        )
        top[COMPETITORS] = np.bincount(candidate_ids, minlength=len(top))

    columns = ["потенциал", "ожидаемое", "объектов темы", "до гостиницы, м", COMPETITORS]
    layer = top[columns + ["geometry"]]
    table = layer.drop(columns="geometry").round(2).reset_index(drop=True)
    text = (f"{city}. У гостиниц в пределах {MAX_HOTEL_M} м отобрано "
            f"{len(near_hotel)} из {len(eligible)} ячеек с положительным потенциалом "
            f"в диапазоне обучения. В таблице {len(top)} ячеек.")
    if len(top):
        low, high = top[COMPETITORS].min(), top[COMPETITORS].max()
        text += f" В радиусе {COMPETITOR_RADIUS_M} м от их центров от {low} до {high} ресторанов."
    return {"name": NAME, "layer": layer, "column": COMPETITORS, "table": table, "text": text}
