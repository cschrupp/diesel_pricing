"""Spanish names of the recorded rules, cases and crises. Only wording: every number comes from the evidence."""

from __future__ import annotations

PROPOSALS = ("AVERAGE_6M_SAFE", "CAP_100_SAFE")  # shown side by side; the owner has not chosen between them
TODAY = {"TODAY": "TODAY", "AVERAGE_USD": "AVERAGE_6M_SAFE", "CAP_USD": "CAP_100_SAFE"}  # rules of the study of today's rule -> rules of the page
HELD = {"USD_BCB": "USD", "BOB": "BOB"}  # the owner's design (2026-12-24): all in dollars, from the central bank's reserves; beside it, the fund in bolivianos
MAIN_CASES = ("ORDINARY", "MEAN_REVERTING", "NOW", "REAL_HISTORY", "WAR", "DOLLARS", "BOTH")
LINKS = {  # how many dollars there are for diesel: (what is assumed, short name)
    "FREE": ("Las reservas del Banco Central nunca limitan la compra", "Casi siempre alcanzan"),
    "FITTED": ("Nunca menos de USD 4,5 millones al día, y más si hay reservas", "Al menos USD 4,5 millones al día"),
    "STEADY": ("Siempre USD 4,9 millones al día, aunque el diésel se encarezca", "Siempre USD 4,9 millones al día"),
}
RECORDED_LINK = "El de los estudios anteriores: las reservas limitan, sin un mínimo"

VALVE = "Con válvula de seguridad."
RULES = {  # id: (name, short name, how it works)
    "AVERAGE_6M_SAFE": ("Promedio de seis meses, con válvula", "Promedio 6 meses", "Cada mes el precio sigue el costo promedio de los últimos seis meses."),
    "CAP_100_SAFE": ("Tope de Bs 1 al mes, con válvula", "Tope Bs 1", "El precio sigue el costo, pero no sube ni baja más de Bs 1 por litro al mes."),
    "CAP_060_SAFE": ("Tope de Bs 0,60 al mes, con válvula", "Tope Bs 0,60", "Igual que el tope de Bs 1, con pasos de Bs 0,60."),
    "CAP_030_SAFE": ("Tope de Bs 0,30 al mes, con válvula", "Tope Bs 0,30", "Igual que el tope de Bs 1, con pasos de Bs 0,30."),
    "CAP_150_SAFE": ("Tope de Bs 1,50 al mes, con válvula", "Tope Bs 1,50", "Igual que el tope de Bs 1, con pasos de Bs 1,50."),
    "CAP_060_DOWN_100_SAFE": ("Tope de Bs 0,60 al subir y Bs 1 al bajar, con válvula", "Tope 0,60 / 1", "Sube despacio y baja algo más rápido."),
    "AVERAGE_4M_SAFE": ("Promedio de cuatro meses, con válvula", "Promedio 4 meses", "Cada mes el precio sigue el costo promedio de los últimos cuatro meses."),
    "AVERAGE_12M_SAFE": ("Promedio de doce meses, con válvula", "Promedio 12 meses", "Cada mes el precio sigue el costo promedio de los últimos doce meses."),
    "AVERAGE_6M_CAP_060_SAFE": ("Promedio de seis meses y tope de Bs 0,60, con válvula", "Promedio 6 + tope", "Sigue el promedio de seis meses, en pasos de hasta Bs 0,60."),
    "CORRIDOR_SAFE": ("Banda ancha de precio internacional, con válvula", "Banda ancha", "El fondo actúa solo cuando el diésel internacional sale de una banda amplia."),
    "PASS_SAFE": ("Traspaso mensual del costo, con válvula", "Traspaso + válvula", "El precio copia el costo de cada mes, con un pequeño aporte al fondo."),
    "PASS": ("Traspaso mensual del costo, sin aporte ni válvula", "Traspaso", "El precio copia el costo de cada mes. No es la regla de hoy."),
    "CAP_060": ("Tope de Bs 0,60 al mes, sin válvula", "Tope 0,60 sin válvula", "El precio nunca se mueve más de Bs 0,60 al mes, aunque el fondo se agote."),
    "CAP_100": ("Tope de Bs 1 al mes, sin válvula", "Tope 1 sin válvula", "El precio nunca se mueve más de Bs 1 al mes, aunque el fondo se agote."),
}

CASES = {
    "ORDINARY": "Años normales",
    "FAT_TAILS": "Saltos bruscos del diésel y del dólar",
    "WAR": "Guerra: diésel +30% por seis meses",
    "DOLLARS": "Escasez de dólares",
    "BOTH": "Guerra y escasez de dólares a la vez",
    "RECESSION_5": "Recesión: 5% menos diésel por un año",
    "RECESSION_10": "Recesión: 10% menos diésel por un año",
    "RECESSION_20_LONG": "Recesión profunda: 20% menos por dos años",
    "BORDER_GRADUAL": "Frontera: sale 4% por cada 10 puntos de diferencia",
    "BORDER_10": "Frontera: la salida empieza con 10% de diferencia",
    "BORDER_20": "Frontera: la salida empieza con 20% de diferencia",
    "BORDER_30": "Frontera: la salida empieza con 30% de diferencia",
    "BORDER_PERU": "Frontera: vecino mucho más caro (Perú)",
    "BORDER_NEIGHBOURS_HOLD": "Frontera: los vecinos congelan su precio en dólares",
    "DOLLARS_RECESSION_10": "Escasez de dólares y recesión de 10%",
    "BOTH_BORDER_GRADUAL": "Guerra, escasez de dólares y frontera gradual",
    "BOTH_BORDER_10": "Guerra, escasez de dólares y frontera desde 10%",
    "BOTH_BORDER_20": "Guerra, escasez de dólares y frontera desde 20%",
    "EVERYTHING": "Todo a la vez: guerra, dólares, recesión y frontera",
}

LONG_CASES = {  # only in the study of the fund in dollars
    "LONG_12": "Escasez de dólares de un año, USD 100 millones al mes",
    "LONG_24": "Escasez de dólares de dos años, USD 50 millones al mes",
    "LONG_24_DEEP": "Escasez de dólares de dos años, USD 100 millones al mes",
}

TODAY_CASES = {  # the main cases of the study of today's rule that the others do not have
    "MEAN_REVERTING": "Años normales, si el diésel vuelve a su precio de antes",
    "NOW": "Años normales, desde los precios del 22 de diciembre",
    "REAL_HISTORY": "Precios diarios reales desde 2006, con el dólar fijo",
}

NO_CRISIS = "NO CRISIS"
CRISES = {
    NO_CRISIS: ("Sin crisis", "Los mismos futuros, sin ningún golpe añadido."),
    "H01 1973 oil embargo": ("Embargo petrolero de 1973", "El petróleo sube 207% y ya no baja."),
    "H02 Iran oil shock": ("Crisis de Irán de 1979", "El petróleo sube 71% y ya no baja."),
    "H03 1986 oil collapse": ("Caída del petróleo de 1986", "El diésel baja 45% por un año; después queda la mitad de la baja."),
    "H04 Gulf oil shock": ("Guerra del Golfo de 1990", "El diésel sube 66% por cinco meses y vuelve a lo normal."),
    "H05 Katrina and Rita": ("Huracanes Katrina y Rita, 2005", "El diésel sube 22% por tres meses."),
    "H06 Bolivia road blocks": ("Bloqueos de caminos en Bolivia", "Las cargas llegan 23 días tarde durante un mes."),
    "H07 Nepal border crisis": ("Cierre de frontera como en Nepal", "Se pierde la mitad de las cargas por cinco meses."),
    "H08 Sri Lanka FX crisis": ("Crisis cambiaria como en Sri Lanka", "El dólar sube 81% y ya no baja."),
    "H09 Panama drought": ("Sequía en el canal de Panamá", "Flete y prima 12% más caros y cuatro días de demora por ocho meses."),
    "S10 Regional export ban": ("Un vecino prohíbe exportar", "Se pierde 35% de las cargas por cuatro meses."),
    "S11 Border price jump": ("Salto del precio en los países vecinos", "Los vecinos venden 50% más caro por nueve meses."),
    "S12 Durable diesel scarcity": ("Escasez mundial duradera", "El diésel sube 65% y ya no baja."),
    "S13 Maritime and FX shock": ("Crisis marítima y del dólar", "Petróleo +75%, flete +60%, dólar +60% y salida de dólares."),
    "S14 Back-to-back shocks": ("Dos crisis seguidas", "Petróleo +30% por cuatro meses; luego flete +35% y 40% de cargas perdidas."),
    "S15 Local export recession": ("Recesión y menos exportaciones", "Se usa 15% menos diésel y salen USD 75 millones más al mes por 18 meses."),
}

COSTS = {"BENCHMARK": "Diésel en Estados Unidos", "PREMIUM": "Prima del proveedor", "FREIGHT": "Transporte hasta Bolivia", "IMPORT_COSTS": "Otros gastos de importación", "MARGIN": "Márgenes de venta y almacenaje"}
HISTORY = (("Hasta diciembre de 2025", 3.72), ("Diciembre de 2025", 9.80), ("18 de septiembre de 2026", 17.95), ("24 de noviembre de 2026", 20.57), ("30 de noviembre de 2026", 18.86), ("15 de diciembre de 2026", 17.67), ("24 de diciembre de 2026", 17.18))  # press, below
PRESS = (("Economy, 19/9/2026", "https://www.economy.com.bo/articulo/economia/menos-ano-precio-diesel-aumento-mas-triple-pasar-bs-372-bs-1795-litro/20260919114929024132.html"),
         ("El País, 1/12/2026", "https://elpais.bo/nacional/20261201_crece-desconfianza-por-formula-cambiante-de-calculo-de-diesel.html"),
         ("Red Uno, 10/12/2026", "https://www.reduno.com.bo/economia/anh-revela-como-se-calcula-el-precio-final-del-diesel-20261210185516"),
         ("ABI, 24/12/2026", "https://abi.bo/el-precio-del-litro-de-diesel-baja-a-bs-1718-en-el-pais/"))
PRICE_NOW = {"date": "2026-12-24", "bob": 17.18}  # the last of HISTORY
SYMBOLS = (("PR", "Precio de referencia: la cotización Argus del diésel en Houston", "BENCHMARK"), ("Premio", "Lo que cobra el proveedor por encima de la cotización", "PREMIUM"), ("CTrans", "Transporte internacional y nacional", "FREIGHT"),
           ("CAlm", "Almacenaje", None), ("CInsp", "Inspección", None), ("CFin", "Costo financiero", None), ("CAd", "Aduana", None), ("OCL", "Otros costos de logística", None))
ASSUMPTIONS = (
    ("Diésel que necesita el país", "6,5 millones de litros al día; 0,5 se producen aquí", "Entregas de YPFB en 2025: 6,56 millones, 91% importado"),
    ("Cuánto baja la compra si sube el precio", "0,1% por cada 1%", "Despachos y precios desde 2025"),
    ("Crédito de los proveedores", "USD 500 millones, 43% ya usado, a 120 días", "Prensa y cuentas de YPFB de 2025. No se vio un contrato"),
    ("Quién rellena el fondo", "El Banco Central cambia los bolivianos del fondo por dólares, al cambio del día. No pone dinero", "Lectura del diseño del dueño del proyecto"),
    ("Cuándo deja de rellenar", "Mientras faltan dólares", "Supuesto propio. No hay una definición oficial de escasez"),
    ("Dólares que el fondo no presta", "USD 106 millones, para sus propios pagos", "Igual al nivel que protege la válvula"),
    ("Dólares del país al empezar", "USD 776 millones en divisas; 255 pasan al fondo", "Banco Central, noviembre de 2026, preliminar"),
    ("Dólares para diésel cuando escasean", "Hasta USD 12 millones al día, y nada si quedan USD 50 millones", "Supuesto propio. No explica 2025: ver “Cuánto diésel faltaría”"),
    ("Saltos del dólar", "Cuatro estados: calma, tensión, crisis y congelamiento", "Supuesto propio"),
    ("Diésel en tanques", "10 días", "Supuesto propio"),
    ("Viaje de cada carga", "20 días, con una carga cada 5", "Supuesto propio"),
    ("Precio en países vecinos", "USD 1,56 por litro", "Prensa, 24 de noviembre de 2026, promedio de cinco países"),
)

SOURCES = {
    "DOLLAR": ("El fondo guardado en dólares", "docs/studies/dollar-fund/evidence/998262da62e0bbdc"),
    "S11": ("Reglas de precio con un solo fondo", "docs/slices/S11/evidence/77ec183a326d4bcf"),
    "PLANNING": ("Planificar, recesión y fronteras", "docs/studies/planning/evidence/675dabfec8f18f89"),
    "TODAY_DOLLAR": ("La regla de hoy junto al fondo en dólares", "docs/studies/todays-rule-dollar/evidence/3a5f9a95661fdbaf"),
    "TODAY": ("La regla de hoy junto al fondo en bolivianos", "docs/studies/todays-rule/evidence/bed5fa7cb6ba09dd"),
    "S02": ("Costo y precio por litro", "docs/slices/S02/evidence/b1564d6649806ecc"),
    "S07": ("Pronósticos del diésel", "docs/slices/S07/evidence/c84668ae7a1998b2"),
    "S08-GEO": ("Crisis externas y escasez de dólares", "docs/slices/S08-GEO/evidence/d1790b544ec1cfca"),
    "S09": ("Coberturas y reserva en dólares", "docs/slices/S09/evidence/1bf8ed72cc07a90c"),
    "S10": ("Impuestos, compras y apoyo", "docs/slices/S10/evidence/22264dee98530b26"),
    "S01": ("Inventario de datos y normas", "docs/slices/S01/evidence/425940cecebf33dc"),
}
DOLLAR_LIMIT = ("El fondo en dólares, con cuatro supuestos sobre los dólares", "docs/studies/dollar-fund/evidence/dollar_limit_check.json")
UNSEEN = ("Quince crisis no vistas por las reglas", "docs/studies/unseen-crises/evidence/results.json")

HEDGES = {"NONE": "Sin dinero adicional", "FUND_BOB": "Más bolivianos en el fondo", "IMPORTER_BOB": "Bolivianos para el importador", "USD_RESERVE": "Dólares apartados",
          "CALL_6M": "Opciones de compra a seis meses", "COLLAR_6M": "Collares a seis meses", "FUTURES_6M": "Futuros, mitad de lo importado", "FUTURES_6M_QUARTER": "Futuros, un cuarto de lo importado"}
PURCHASES = {"TODAY": "Programa actual", "CHEAPEST": "Mezcla más barata", "SPREAD": "Máximo 40% por proveedor y ruta", "TODAY_STOCK_30": "30 días de reserva en tanques, no 10",
             "SPREAD_STOCK_30": "Límite de 40% y 30 días de reserva", "GOVERNOR_LOW": "Costos que declaró el gobernador (margen bajo)", "GOVERNOR_HIGH": "Costos que declaró el gobernador (margen alto)"}
SUPPORT = {"VAT_CUT": "Bajar el IVA a todo el diésel", "CASH": "Efectivo a personas vulnerables", "VOUCHER": "Vales de combustible con tope", "TRANSIT": "Pago al transporte público"}
EVENTS = {"ORDINARY": "Años normales", "WAR_ONLY": "Guerra", "SHORTAGE_ONLY": "Escasez de dólares", "LINKED": "Las dos a la vez"}
CONTROLLERS = {"PASS_THROUGH": "Traspaso mensual", "ADAPTIVE": "Tope que se adapta al fondo", "CAP_060": "Tope de Bs 0,60"}

SERIES = {"V01_EIA_GULF_ULSD_M_TRANSCRIBED": "Diésel del Golfo de EE. UU., mensual (copia del prototipo)", "EIA_GULF_ULSD_M": "Diésel del Golfo de EE. UU., mensual (EIA)",
          "EIA_GULF_ULSD_D": "Diésel del Golfo de EE. UU., diario (EIA)", "ARGUS_ULSD_COLONIAL_62_D": "Argus Colonial 62, diario: la referencia legal", "BCB_OFFICIAL_FX_D": "Tipo de cambio oficial del BCB, diario"}

CAVEATS = (
    "Son resultados de un modelo bajo supuestos. No son probabilidades para Bolivia ni un pronóstico.",
    "Ninguna regla está recomendada ni aprobada. La página muestra dos lado a lado, sin elegir.",
    "El fondo guarda dólares que salen de las reservas del Banco Central. No crea dólares nuevos: si faltan para importar, falta diésel con cualquier regla.",
    "En una crisis grave el fondo sobrevive porque el precio sube, no porque absorba el golpe.",
    "La válvula debe actuar de forma automática. No se verificó si la ley lo permite.",
    "No se sabe cuánto diésel faltaría. El mismo modelo da desde menos de 1% hasta cerca de 30% en años normales, según cuántos dólares se suponga que hay.",
    "Las simulaciones parten de los costos del 30 de noviembre de 2026, cuando el litro valía Bs 18,86. No es el precio de hoy. Con los precios del 22 de diciembre, el orden de las reglas es el mismo.",
)
GAPS = (
    ("El fondo en dólares no tuvo crisis nuevas", "Las quince crisis ya se conocían cuando se diseñó. Sirven para comparar, no como prueba a ciegas."),
    ("Con el fondo en dólares se probaron solo dos reglas", "Las otras doce están calculadas solo con el fondo en bolivianos. Tampoco se hizo en dólares la prueba que compara con la regla que deja menos diésel sin entregar."),
    ("Prestar o no los dólares del fondo", "Si los dólares siempre escasean, el fondo los presta al importador y no los recupera. Guardarlos solo para sus pagos parece más seguro, pero se vio después de los resultados y falta probarlo."),
    ("No se sabe cuántos dólares habrá para diésel", "Los datos de 2022 a 2025 no permiten decidir entre los supuestos probados, y desde junio de 2026 el dólar flota. Por eso el diésel que faltaría se muestra como un rango."),
    ("La regla de hoy está simplificada", "Se usa el precio público del Golfo de EE. UU. El Decreto 5792, del 18 de diciembre, permite cambiar también otros costos dentro de la banda. Eso no está incluido."),
    ("Falta una revisión independiente", "Quien escribió las reglas escribió también el simulador. Las quince crisis las escribió el dueño del proyecto, que ya había visto resultados."),
    ("No hay réplica exacta del cálculo de la ANH", "Faltan las cotizaciones de Argus, las hojas de cálculo de la ANH y el texto de varias normas. Donde hace falta se usa el diésel del Golfo de EE. UU. como aproximación."),
    ("El impuesto IEHD no está incluido", "No se conoce su monto ni su lugar en el cálculo del IVA."),
    ("El crédito de proveedores es una cifra de prensa", "USD 500 millones, 43% usado, sin contrato de diésel a la vista y sin cobrar intereses."),
    ("La respuesta de la demanda es un solo número", "Si el precio sube 1%, la demanda baja 0,1%. Se probaron también 0 y 0,37%."),
    ("Las cargas perdidas se reponen demasiado rápido", "El simulador vuelve a pedir la carga cinco días después. Los cierres de frontera duelen menos de lo que deberían."),
    ("No se incluye la inflación general", "Tampoco el costo de controlar la frontera ni un aumento repentino de la demanda, como una cosecha."),
    ("Las coberturas y los apoyos se estudiaron aparte", "No están combinados con las reglas de precio de este panel."),
)
GLOSSARY = (
    ("Fondo de estabilización", "Dinero que paga la diferencia cuando el precio está por debajo del costo y que se recupera cuando está por encima."),
    ("Aporte inicial", "El único dinero público que entra al fondo, el primer día: USD 255 millones de las reservas del Banco Central. Después no hay préstamos."),
    ("Válvula de seguridad", "Si el fondo va a terminar el mes con menos de USD 106 millones (Bs 1.250 millones al cambio inicial), el precio puede pasar el tope, con siete días de aviso, hasta el costo más Bs 1."),
    ("Rellenar el fondo", "Cambiar por dólares los bolivianos que el fondo cobró. Lo hace el Banco Central, al cambio del día."),
    ("El fondo se atrasa", "Debe más de Bs 10 millones después de la fecha de pago. El límite es menos de 1% de los futuros simulados, con margen estadístico."),
    ("Futuro simulado", "Una historia posible de 36 meses del diésel y del dólar. Cada resultado usa 5.000 futuros, iguales para todas las reglas."),
    ("Diésel que falta", "Parte de los litros pedidos que los surtidores no pueden vender por falta de producto. Depende de cuántos dólares se suponga que hay."),
    ("Regla de hoy", "La que usa la ANH: el promedio de siete cotizaciones del diésel. El precio cambia cuando ese promedio se mueve 5% o más. No tiene fondo."),
    ("Prueba de abastecimiento", "La regla deja sin entregar a lo sumo 0,5 puntos más que la mejor regla en el mismo caso. No significa que alcance el diésel. Usa un solo supuesto sobre los dólares y el fondo en bolivianos."),
    ("Alza brusca", "Una subida de más de Bs 1 por litro de un mes a otro."),
    ("Rango de ocho de cada diez", "Ocho de cada diez casos simulados caen dentro del rango; uno queda por debajo y uno por encima."),
    ("Aproximación (proxy)", "Un dato parecido al que haría falta, usado porque el exacto no está disponible."),
)

__all__ = [n for n in dir() if n.isupper()]
