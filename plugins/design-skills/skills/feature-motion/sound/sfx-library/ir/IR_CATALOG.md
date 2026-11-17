# Импульсы помещений

Собирается командой `python3 kit/space.py ir-fetch`. RT60 — время спада на 60 дБ (по T30), яркость — RT60 на 8 кГц к RT60 на 500 Гц, C80 — ясность в дБ (больше — суше и разборчивее).

| Группа | Что это | Импульсов |
|---|---|---|
| `bath` | ванная | 10 |
| `hall` | зал | 34 |
| `home` | жилая комната | 35 |
| `office` | офис, класс, коридор | 80 |
| `outdoor` | улица и природа | 82 |
| `public` | кафе, магазин | 44 |
| `space` | прочее | 34 |
| `stair` | лестница | 10 |
| `tunnel` | тоннель, переход, паркинг | 51 |
| `vehicle` | транспорт | 5 |

Источники и права — поле `license` в `ir_catalog.json`; файлы импульсов не раздавать, только использовать в своих работах.

## bath — ванная

| Код | Место | RT60, с | 125 / 500 / 2к / 8к | C80 | Яркость | Источник |
|---|---|---|---|---|---|---|
| `ir_bath_001` | Bathroom Small | 0.4 | 0.51 / 0.44 / 0.37 / 0.29 | 14.0 | 0.66 | mit |
| `ir_bath_002` | Bathroom | 0.37 | 0.29 / 0.42 / 0.37 / 0.31 | 15.3 | 0.74 | mit |
| `ir_bath_003` | Bathroom | 0.75 | 0.65 / 0.72 / 0.8 / 0.7 | 8.3 | 0.97 | mit |
| `ir_bath_004` | Bathroom MITCampus | 0.86 | 0.97 / 0.91 / 0.85 / 0.72 | 6.7 | 0.79 | mit |
| `ir_bath_005` | Shower | 0.19 | 0.2 / 0.2 / 0.19 / 0.15 | 24.9 | 0.75 | mit |
| `ir_bath_006` | Office Bathroom | 0.52 | 0.59 / 0.62 / 0.43 / 0.33 | 15.5 | 0.53 | mit |
| `ir_bath_007` | Shower | 1.1 | 1.34 / 1.12 / 0.7 / 0.58 | 5.5 | 0.52 | mit |
| `ir_bath_008` | Office Bathroom | 0.41 | 0.56 / 0.52 / 0.41 / 0.34 | 13.5 | 0.65 | mit |
| `ir_bath_009` | Bathroom | 0.53 | 0.41 / 0.53 / 0.51 / 0.47 | 13.8 | 0.89 | mit |
| `ir_bath_010` | Bathroom | 1.49 | 0.92 / 0.89 / 0.69 / 0.55 | 6.1 | 0.62 | mit |

## hall — зал

| Код | Место | RT60, с | 125 / 500 / 2к / 8к | C80 | Яркость | Источник |
|---|---|---|---|---|---|---|
| `ir_hall_001` | MITCampus Atrium | 1.23 | 1.19 / 1.24 / 1.2 / 1.04 | 8.8 | 0.84 | mit |
| `ir_hall_002` | Gym | 1.58 | 1.15 / 1.39 / 1.65 / 1.0 | 1.7 | 0.72 | mit |
| `ir_hall_003` | Train Station South Station Boston | 3.6 | 3.57 / 2.5 / 1.72 / 0.3 | 5.7 | 0.12 | mit |
| `ir_hall_004` | Mall Food Court Burlington Mall | 1.84 | 2.18 / 1.12 / 1.1 / 0.67 | 2.5 | 0.6 | mit |
| `ir_hall_005` | Gym Weight Room | 1.14 | 1.3 / 1.13 / 0.74 / 0.5 | 7.4 | 0.44 | mit |
| `ir_hall_006` | Campground Dininghall | 0.66 | 0.58 / 0.63 / 0.73 / 0.59 | 7.1 | 0.94 | mit |
| `ir_hall_007` | Campground Dininghall | 0.59 | 0.46 / 0.57 / 0.68 / 0.66 | 12.2 | 1.16 | mit |
| `ir_hall_008` | Swimming Pool | 0.82 | 0.55 / 0.86 / 0.83 / 0.66 | 15.8 | 0.77 | mit |
| `ir_hall_009` | Hotel Ballroom | 0.51 | 0.57 / 0.35 / 0.52 / 0.41 | 15.2 | 1.17 | mit |
| `ir_hall_010` | MITCampus Atrium | 0.14 | 0.13 / 0.14 / 0.15 / 0.14 | 37.1 | 1.0 | mit |
| `ir_hall_011` | Movie Theater | 0.48 | 0.55 / 0.35 / 0.53 / 0.58 | 15.6 | 1.66 | mit |
| `ir_hall_012` | MITCampus Atrium | 0.58 | 0.63 / 0.54 / 0.47 / 0.46 | 12.5 | 0.85 | mit |
| `ir_hall_013` | MITCampus Atrium | 0.64 | 0.64 / 0.63 / 0.65 / 0.55 | 8.0 | 0.87 | mit |
| `ir_hall_014` | Gym Weight Room | 0.42 | 0.37 / 0.41 / 0.38 / 0.39 | 12.6 | 0.95 | mit |
| `ir_hall_015` | MITCampus Atrium | 0.13 | 0.12 / 0.12 / 0.13 / 0.13 | 45.1 | 1.08 | mit |
| `ir_hall_016` | MITCampus Atrium | 0.38 | 0.29 / 0.23 / 0.32 / 0.28 | 14.2 | 1.22 | mit |
| `ir_hall_017` | Outside Entrance Of Lexington Public Library | 0.23 | 0.19 / 0.22 / 0.24 / 0.22 | 24.2 | 1.0 | mit |
| `ir_hall_018` | Boston Publi Library | 1.25 | 0.69 / 1.26 / 1.26 / 0.85 | 7.8 | 0.67 | mit |
| `ir_hall_019` | Auditorium | 0.92 | 1.1 / 0.88 / 0.65 / 0.34 | 7.1 | 0.39 | mit |
| `ir_hall_020` | MITCampus Atrium | 0.24 | 0.25 / 0.22 / 0.25 / 0.25 | 13.1 | 1.14 | mit |
| `ir_hall_021` | Convocation Mall | 0.88 | 0.91 / 0.83 / 0.85 / 0.88 | 11.4 | 1.06 | echothief |
| `ir_hall_022` | Hepner Hall | 1.28 | 1.31 / 1.24 / 0.92 / 0.95 | 2.3 | 0.77 | echothief |
| `ir_hall_023` | Tijuana Mall | 1.27 | 1.25 / 1.22 / 0.95 / 1.36 | 3.2 | 1.11 | echothief |
| `ir_hall_024` | Warren Lecture Hall2005 | 1.37 | 1.36 / 1.25 / 1.18 / 1.57 | 3.3 | 1.26 | echothief |
| `ir_hall_025` | Conrad Prebys Concert Hall Seat F111 | 1.36 | 1.44 / 1.41 / 1.28 / 1.42 | 3.4 | 1.01 | echothief |
| `ir_hall_026` | Mills Greek Theater | 0.59 | 0.59 / 0.57 / 0.57 / 0.64 | 7.9 | 1.12 | echothief |
| `ir_hall_027` | Naumburg Bandshell | 0.26 | 0.3 / 0.32 / 0.16 / 0.1 | 25.6 | 0.31 | echothief |
| `ir_hall_028` | Space4Art Gallery | 1.35 | 1.22 / 1.36 / 1.42 / 1.17 | 2.8 | 0.86 | echothief |
| `ir_hall_029` | Steinman Hall | 1.1 | 1.08 / 0.98 / 1.06 / 1.32 | 1.4 | 1.35 | echothief |
| `ir_hall_030` | Galbraith Hall | 0.89 | 1.14 / 0.81 / 0.67 / 0.61 | 8.0 | 0.75 | echothief |
| `ir_hall_031` | Geisel Library | 0.92 | 1.29 / 0.94 / 0.73 / 1.14 | -0.3 | 1.21 | echothief |
| `ir_hall_032` | Love Library | 1.93 | 1.79 / 1.63 / 1.67 / 2.27 | 4.1 | 1.39 | echothief |
| `ir_hall_033` | Pacific Hall | 0.95 | 1.42 / 1.0 / 0.76 / 1.35 | 11.1 | 1.35 | echothief |
| `ir_hall_034` | Pepper Canyon Hall | 1.1 | 1.3 / 1.21 / 0.83 / 1.39 | 9.0 | 1.15 | echothief |

## home — жилая комната

| Код | Место | RT60, с | 125 / 500 / 2к / 8к | C80 | Яркость | Источник |
|---|---|---|---|---|---|---|
| `ir_home_001` | Bedroom | 0.34 | 0.32 / 0.3 / 0.33 / 0.34 | 16.5 | 1.13 | mit |
| `ir_home_002` | Bedroom | 0.35 | 0.29 / 0.3 / 0.37 / 0.33 | 14.7 | 1.1 | mit |
| `ir_home_003` | Living Room Large | 0.5 | 0.41 / 0.62 / 0.52 / 0.39 | 12.9 | 0.63 | mit |
| `ir_home_004` | Bedroom | 0.31 | 0.26 / 0.28 / 0.23 / 0.22 | 16.8 | 0.79 | mit |
| `ir_home_005` | Bedroom | 0.36 | 0.26 / 0.34 / 0.4 / 0.33 | 12.0 | 0.97 | mit |
| `ir_home_006` | Livingroom | 0.29 | 0.2 / 0.25 / 0.23 / 0.22 | 16.9 | 0.88 | mit |
| `ir_home_007` | Kitchen | 0.46 | 0.42 / 0.49 / 0.38 / 0.37 | 14.0 | 0.76 | mit |
| `ir_home_008` | Bedroom | 0.31 | 0.31 / 0.3 / 0.33 / 0.3 | 18.2 | 1.0 | mit |
| `ir_home_009` | Master Bedroom | 0.61 | 0.45 / 0.7 / 0.56 / 0.46 | 8.7 | 0.66 | mit |
| `ir_home_010` | Livingroom | 0.38 | 0.24 / 0.33 / 0.36 / 0.35 | 11.4 | 1.06 | mit |
| `ir_home_011` | Kitchen | 0.28 | 0.25 / 0.22 / 0.3 / 0.26 | 19.7 | 1.18 | mit |
| `ir_home_012` | Livingroom | 0.36 | 0.24 / 0.31 / 0.36 / 0.28 | 14.2 | 0.9 | mit |
| `ir_home_013` | Bedroom | 0.68 | 0.29 / 0.35 / 0.42 / 0.43 | 10.5 | 1.23 | mit |
| `ir_home_014` | Bedroom | 0.21 | 0.21 / 0.21 / 0.18 / 0.16 | 24.7 | 0.76 | mit |
| `ir_home_015` | Diningroom | 0.95 | 1.3 / 1.02 / 0.88 / 0.63 | 5.2 | 0.62 | mit |
| `ir_home_016` | Babys Room | 0.41 | 0.43 / 0.49 / 0.38 / 0.34 | 12.4 | 0.69 | mit |
| `ir_home_017` | Campground AFrame Cabin | 0.22 | 0.27 / 0.22 / 0.23 / 0.19 | 23.5 | 0.86 | mit |
| `ir_home_018` | Bedroom | 0.41 | 0.43 / 0.42 / 0.36 / 0.3 | 13.1 | 0.71 | mit |
| `ir_home_019` | Bedroom | 0.46 | 0.39 / 0.49 / 0.39 / 0.3 | 11.8 | 0.61 | mit |
| `ir_home_020` | Livingroom | 0.64 | 0.4 / 0.59 / 0.68 / 0.57 | 8.4 | 0.97 | mit |
| `ir_home_021` | Kitchen | 0.53 | 0.36 / 0.53 / 0.54 / 0.42 | 9.8 | 0.79 | mit |
| `ir_home_022` | Home Foyer | 0.85 | 0.72 / 0.93 / 0.82 / 0.61 | 5.6 | 0.66 | mit |
| `ir_home_023` | Campground Cabin Livingroom | 1.66 | 1.02 / 1.74 / 1.54 / 0.98 | 3.0 | 0.56 | mit |
| `ir_home_024` | Campground Cabin | 0.65 | 0.49 / 0.47 / 0.71 / 0.68 | 8.6 | 1.45 | mit |
| `ir_home_025` | Bedroom | 0.36 | 0.28 / 0.38 / 0.35 / 0.32 | 15.1 | 0.84 | mit |
| `ir_home_026` | Kitchen | 0.39 | 0.42 / 0.34 / 0.4 / 0.36 | 12.3 | 1.06 | mit |
| `ir_home_027` | Basement Storage | 0.23 | 0.14 / 0.18 / 0.23 / 0.24 | 22.0 | 1.33 | mit |
| `ir_home_028` | Kitche Pantry | 0.3 | 0.51 / 0.3 / 0.25 / 0.17 | 18.9 | 0.57 | mit |
| `ir_home_029` | Living Room | 1.39 | 1.4 / 0.55 / 0.45 / 0.39 | 11.1 | 0.71 | mit |
| `ir_home_030` | Back Porch Of Suburban Home | 0.25 | 0.17 / 0.23 / 0.23 / 0.21 | 21.0 | 0.91 | mit |
| `ir_home_031` | Kitchen | 0.41 | 0.29 / 0.41 / 0.42 / 0.41 | 13.2 | 1.0 | mit |
| `ir_home_032` | Porch Of Suburban House | 0.31 | 0.39 / 0.27 / 0.4 / 0.21 | 19.6 | 0.78 | mit |
| `ir_home_033` | Living Room | 0.36 | 0.3 / 0.38 / 0.36 / 0.36 | 15.9 | 0.95 | mit |
| `ir_home_034` | Diningroom | 0.93 | 0.55 / 0.61 / 0.53 / 0.36 | 10.1 | 0.59 | mit |
| `ir_home_035` | Basement Of Suburban Home | 0.52 | 0.3 / 0.33 / 0.49 / 0.42 | 13.5 | 1.27 | mit |

## office — офис, класс, коридор

| Код | Место | RT60, с | 125 / 500 / 2к / 8к | C80 | Яркость | Источник |
|---|---|---|---|---|---|---|
| `ir_office_001` | Office Large Brick Walled Open Plan Office | 0.12 | 0.07 / 0.12 / 0.12 / 0.11 | 196.7 | 0.92 | mit |
| `ir_office_002` | Office Small | 0.31 | 0.43 / 0.31 / 0.22 / 0.24 | 18.5 | 0.77 | mit |
| `ir_office_003` | Office | 0.23 | 0.29 / 0.25 / 0.16 / 0.14 | 24.2 | 0.56 | mit |
| `ir_office_004` | Office Foyer | 0.3 | 0.28 / 0.27 / 0.26 / 0.25 | 13.9 | 0.93 | mit |
| `ir_office_005` | Classroom | 0.48 | 0.69 / 0.39 / 0.33 / 0.27 | 13.9 | 0.69 | mit |
| `ir_office_006` | Classroom | 0.58 | 0.64 / 0.61 / 0.51 / 0.37 | 11.6 | 0.61 | mit |
| `ir_office_007` | Classroom | 0.61 | 0.68 / 0.59 / 0.56 / 0.49 | 8.0 | 0.83 | mit |
| `ir_office_008` | Classroom | 0.99 | 1.15 / 0.94 / 0.85 / 0.76 | 3.5 | 0.81 | mit |
| `ir_office_009` | Classroom | 0.26 | 0.21 / 0.15 / 0.12 / 0.13 | 26.1 | 0.87 | mit |
| `ir_office_010` | Classroom | 0.95 | 0.13 / 0.35 / 0.28 / 0.66 | 2.3 | 1.89 | mit |
| `ir_office_011` | Clasroom | 1.16 | 0.55 / 0.25 / 0.37 / 0.23 | 4.5 | 0.92 | mit |
| `ir_office_012` | Hallway Elementary School | 2.03 | 1.71 / 2.09 / 1.86 / 0.98 | 6.0 | 0.47 | mit |
| `ir_office_013` | Hallway MIT | 1.05 | 1.01 / 1.12 / 0.9 / 0.71 | 5.0 | 0.63 | mit |
| `ir_office_014` | Office Conference Room stxts | 0.41 | 0.43 / 0.39 / 0.21 / 0.25 | 14.1 | 0.64 | mit |
| `ir_office_015` | Hallway House | 0.79 | 0.63 / 0.8 / 0.54 / 0.47 | 9.0 | 0.59 | mit |
| `ir_office_016` | Office Conference Room | 1.56 | 1.28 / 1.69 / 1.07 / 0.77 | 3.5 | 0.46 | mit |
| `ir_office_017` | Classroom | 0.4 | 0.41 / 0.42 / 0.39 / 0.37 | 11.7 | 0.88 | mit |
| `ir_office_018` | Classroom | 0.87 | 1.15 / 0.85 / 0.73 / 0.76 | 3.4 | 0.89 | mit |
| `ir_office_019` | MITCampus Student Lounge | 1.27 | 0.49 / 0.37 / 0.42 / 0.46 | 6.2 | 1.24 | mit |
| `ir_office_020` | MITCampus Student Lounge | 0.96 | 0.9 / 1.02 / 0.72 / 0.67 | 6.5 | 0.66 | mit |
| `ir_office_021` | Hallway Office | 0.81 | 0.78 / 0.61 / 0.47 / 0.32 | 12.0 | 0.52 | mit |
| `ir_office_022` | MITCampus Student Lounge | 0.53 | 0.47 / 0.43 / 0.55 / 0.55 | 13.7 | 1.28 | mit |
| `ir_office_023` | MITCampus Student Lounge | 0.64 | 0.73 / 0.66 / 0.61 / 0.47 | 12.6 | 0.71 | mit |
| `ir_office_024` | Office Conference Room | 0.46 | 0.55 / 0.46 / 0.42 / 0.44 | 12.0 | 0.96 | mit |
| `ir_office_025` | Classroom | 0.41 | 0.44 / 0.43 / 0.4 / 0.38 | 8.1 | 0.88 | mit |
| `ir_office_026` | Classroom | 0.93 | 0.98 / 0.65 / 0.79 / 0.77 | 4.9 | 1.18 | mit |
| `ir_office_027` | Classroom | 0.73 | 0.85 / 0.73 / 0.65 / 0.49 | 7.5 | 0.67 | mit |
| `ir_office_028` | Classroom | 1.83 | 1.84 / 0.8 / 0.61 / 0.49 | 6.3 | 0.61 | mit |
| `ir_office_029` | Classroom | 0.47 | 0.55 / 0.44 / 0.46 / 0.41 | 8.5 | 0.93 | mit |
| `ir_office_030` | Classroom | 0.52 | 0.45 / 0.49 / 0.53 / 0.52 | 7.9 | 1.06 | mit |
| `ir_office_031` | Classroom | 0.51 | 0.47 / 0.53 / 0.49 / 0.47 | 9.5 | 0.89 | mit |
| `ir_office_032` | MITCampus Computer Room | 0.49 | 0.31 / 0.46 / 0.48 / 0.34 | 8.3 | 0.74 | mit |
| `ir_office_033` | Office Meeting Room | 0.25 | 0.29 / 0.25 / 0.22 / 0.23 | 21.2 | 0.92 | mit |
| `ir_office_034` | Office Foyer | 1.0 | 0.62 / 0.21 / 0.25 / 0.2 | 6.4 | 0.95 | mit |
| `ir_office_035` | Office Kitchen | 0.43 | 0.4 / 0.47 / 0.44 / 0.29 | 16.9 | 0.62 | mit |
| `ir_office_036` | Docrors Office | 1.13 | 0.79 / 0.89 / 0.7 / 0.55 | 6.6 | 0.62 | mit |
| `ir_office_037` | MITDorm Lobby | 0.93 | 0.96 / 0.89 / 0.9 / 0.74 | 4.7 | 0.83 | mit |
| `ir_office_038` | MITCampus Laundry Room | 0.38 | 0.27 / 0.29 / 0.38 / 0.4 | 14.1 | 1.38 | mit |
| `ir_office_039` | Office Foyer | 1.0 | 1.36 / 0.86 / 0.83 / 0.64 | 5.4 | 0.74 | mit |
| `ir_office_040` | Hallway MITInfinite Corridor | 0.65 | 0.63 / 0.62 / 0.64 / 0.39 | 9.7 | 0.63 | mit |
| `ir_office_041` | Hallway MITInfinite Corridor | 1.44 | 1.43 / 1.11 / 0.8 / 0.54 | 7.2 | 0.49 | mit |
| `ir_office_042` | Hallway House | 0.52 | 0.42 / 0.5 / 0.51 / 0.51 | 13.2 | 1.02 | mit |
| `ir_office_043` | Hallway MITCampus | 0.39 | 0.37 / 0.44 / 0.42 / 0.42 | 6.8 | 0.95 | mit |
| `ir_office_044` | Hallway MITCampus | 0.29 | 0.28 / 0.25 / 0.29 / 0.25 | 9.2 | 1.0 | mit |
| `ir_office_045` | MITCampus Drama Room | 0.51 | 0.42 / 0.46 / 0.56 / 0.47 | 10.7 | 1.02 | mit |
| `ir_office_046` | Office Lobby | 0.75 | 0.73 / 0.68 / 0.75 / 0.56 | 9.3 | 0.82 | mit |
| `ir_office_047` | Classroom | 0.64 | 0.57 / 0.68 / 0.67 / 0.52 | 7.3 | 0.76 | mit |
| `ir_office_048` | Hallway MITCampus | 1.22 | 1.07 / 1.32 / 1.21 / 0.96 | 4.7 | 0.73 | mit |
| `ir_office_049` | Classroom | 0.76 | 0.45 / 0.7 / 0.72 / 0.56 | 4.7 | 0.8 | mit |
| `ir_office_050` | Hallway MITCampus | 0.87 | 0.84 / 0.88 / 0.78 / 0.54 | 7.5 | 0.61 | mit |
| `ir_office_051` | Hallway MITCampus | 1.08 | 1.23 / 1.11 / 0.91 / 0.78 | 4.9 | 0.7 | mit |
| `ir_office_052` | Classroom | 0.34 | 0.28 / 0.38 / 0.39 / 0.39 | 4.7 | 1.03 | mit |
| `ir_office_053` | Classroom | 0.49 | 0.49 / 0.51 / 0.47 / 0.44 | 8.7 | 0.86 | mit |
| `ir_office_054` | Classroom | 0.68 | 0.6 / 0.75 / 0.56 / 0.55 | 7.8 | 0.73 | mit |
| `ir_office_055` | Hallway MITCampus | 1.23 | 1.44 / 1.24 / 1.02 / 0.7 | 5.6 | 0.56 | mit |
| `ir_office_056` | Classroom | 0.72 | 0.74 / 0.73 / 0.67 / 0.63 | 6.0 | 0.86 | mit |
| `ir_office_057` | Classroom | 0.82 | 0.31 / 0.53 / 0.43 / 0.37 | 11.6 | 0.7 | mit |
| `ir_office_058` | Classroom | 1.04 | 0.62 / 1.09 / 0.91 / 0.62 | 6.6 | 0.57 | mit |
| `ir_office_059` | Classroom | 0.18 | 0.17 / 0.15 / 0.18 / 0.18 | 16.8 | 1.2 | mit |
| `ir_office_060` | Classroom | 0.38 | 0.33 / 0.34 / 0.31 / 0.33 | 15.7 | 0.97 | mit |
| `ir_office_061` | Classroom | 0.49 | 0.52 / 0.41 / 0.48 / 0.47 | 11.1 | 1.15 | mit |
| `ir_office_062` | Classroom | 0.4 | 0.41 / 0.42 / 0.39 / 0.37 | 11.7 | 0.88 | mit |
| `ir_office_063` | Hallway MITCampus | 1.8 | 1.82 / 1.89 / 1.62 / 1.32 | 2.7 | 0.7 | mit |
| `ir_office_064` | Classroom | 0.64 | 0.57 / 0.63 / 0.62 / 0.53 | 7.9 | 0.84 | mit |
| `ir_office_065` | Classroom | 0.4 | 0.44 / 0.44 / 0.39 / 0.36 | 8.1 | 0.82 | mit |
| `ir_office_066` | MITCampus Student Lounge | 1.94 | 1.95 / 1.47 / 1.04 / 0.59 | 1.5 | 0.4 | mit |
| `ir_office_067` | Hallway MITCampus | 1.33 | 0.81 / 0.17 / 0.26 / 0.65 | 2.9 | 3.82 | mit |
| `ir_office_068` | Classroom | 0.96 | 0.33 / 0.34 / 0.34 / 0.36 | 5.2 | 1.06 | mit |
| `ir_office_069` | Classroom | 0.39 | 0.43 / 0.41 / 0.38 / 0.35 | 11.6 | 0.85 | mit |
| `ir_office_070` | Classroom | 0.41 | 0.33 / 0.27 / 0.4 / 0.35 | 11.9 | 1.3 | mit |
| `ir_office_071` | Classroom | 0.41 | 0.37 / 0.34 / 0.4 / 0.41 | 12.2 | 1.21 | mit |
| `ir_office_072` | Classroom | 0.56 | 0.62 / 0.49 / 0.31 / 0.26 | 12.0 | 0.53 | mit |
| `ir_office_073` | Hallway MITCampus | 1.4 | 0.61 / 0.3 / 0.38 / 0.34 | 3.2 | 1.13 | mit |
| `ir_office_074` | Classroom | 0.45 | 0.29 / 0.41 / 0.38 / 0.38 | 12.7 | 0.93 | mit |
| `ir_office_075` | MITCampus Stduent Lounge | 0.32 | 0.3 / 0.31 / 0.34 / 0.35 | 7.8 | 1.13 | mit |
| `ir_office_076` | Office Conference Room | 0.78 | 0.8 / 0.57 / 0.81 / 0.81 | 6.8 | 1.42 | mit |
| `ir_office_077` | Hallway House | 0.63 | 0.77 / 0.7 / 0.6 / 0.58 | 11.1 | 0.83 | mit |
| `ir_office_078` | Littlefield Lobby | 3.15 | 3.01 / 3.07 / 3.06 / 2.68 | 0.4 | 0.87 | echothief |
| `ir_office_079` | Graffiti Hallway | 2.09 | 2.4 / 2.16 / 1.53 / 1.12 | -1.3 | 0.52 | echothief |
| `ir_office_080` | San Diego Supercomputer Center | 1.04 | 1.15 / 0.99 / 0.89 / 1.11 | 8.3 | 1.12 | echothief |

## outdoor — улица и природа

| Код | Место | RT60, с | 125 / 500 / 2к / 8к | C80 | Яркость | Источник |
|---|---|---|---|---|---|---|
| `ir_outdoor_001` | Parking Lot | 1.4 | 1.74 / 1.32 / 1.0 / 0.43 | 9.2 | 0.33 | mit |
| `ir_outdoor_002` | Outside Harvard Bridge Between Cambridge And Boston | 0.1 | 0.08 / 0.1 / 0.04 / 0.03 | 55.6 | 0.3 | mit |
| `ir_outdoor_003` | Outside Suburban Driveway | 0.15 | 0.11 / 0.13 / 0.13 / 0.11 | 32.9 | 0.85 | mit |
| `ir_outdoor_004` | Outside Streets Of Cambridge | 0.18 | 0.12 / 0.19 / 0.18 / 0.17 | 29.7 | 0.89 | mit |
| `ir_outdoor_005` | Outdoor MITBrick Ampitheater | 0.12 | 0.09 / 0.08 / 0.06 / 0.05 | 58.0 | 0.62 | mit |
| `ir_outdoor_006` | Outside Streets Of Cambridge | 0.14 | 0.07 / 0.1 / 0.09 / 0.07 | 38.4 | 0.7 | mit |
| `ir_outdoor_007` | Outdoor Grassy Field | 0.09 | 0.13 / 0.09 / 0.04 / 0.03 | 52.0 | 0.33 | mit |
| `ir_outdoor_008` | Outside Parking Lot | 0.16 | 0.15 / 0.15 / 0.16 / 0.16 | 31.0 | 1.07 | mit |
| `ir_outdoor_009` | Outside Suburban Backyard | 0.13 | 0.08 / 0.11 / 0.13 / 0.11 | 196.9 | 1.0 | mit |
| `ir_outdoor_010` | Outside Suburban Driveway | 0.13 | 0.12 / 0.12 / 0.13 / 0.12 | 197.1 | 1.0 | mit |
| `ir_outdoor_011` | Outside Streets Of Cambridge | 0.09 | 0.08 / 0.09 / 0.07 / 0.03 | 56.3 | 0.33 | mit |
| `ir_outdoor_012` | Outside MITCampus Courtyard | 0.1 | 0.06 / 0.09 / 0.06 / 0.1 | 56.9 | 1.11 | mit |
| `ir_outdoor_013` | Outside Skatepark | 0.09 | 0.12 / 0.09 / 0.05 / 0.03 | 53.3 | 0.33 | mit |
| `ir_outdoor_014` | Outside Path Around Resevoir | 0.08 | 0.09 / 0.07 / 0.08 / 0.07 | 53.4 | 1.0 | mit |
| `ir_outdoor_015` | Parking Lot | 0.53 | 0.35 / 0.57 / 0.52 / 0.36 | 17.4 | 0.63 | mit |
| `ir_outdoor_016` | Outside Streets Of Cambridge | 0.15 | 0.16 / 0.15 / 0.15 / 0.08 | 35.7 | 0.53 | mit |
| `ir_outdoor_017` | Outside Streets Of Cambridge | 0.13 | 0.11 / 0.11 / 0.07 / 0.11 | 46.6 | 1.0 | mit |
| `ir_outdoor_018` | Outside Streets Of Boston | 2.91 | 1.56 / 0.29 / 0.17 / 0.11 | 6.9 | 0.38 | mit |
| `ir_outdoor_019` | Outside Streets Of Somerville | 0.17 | 0.14 / 0.09 / 0.07 / 0.04 | 29.0 | 0.44 | mit |
| `ir_outdoor_020` | Outside MITCampus | 0.22 | 0.15 / 0.21 / 0.22 / 0.15 | 17.7 | 0.71 | mit |
| `ir_outdoor_021` | Outside Streets Of Boston | 0.34 | 0.42 / 0.3 / 0.29 / 0.19 | 23.9 | 0.63 | mit |
| `ir_outdoor_022` | Outside Streets Of Boston | 0.14 | 0.11 / 0.14 / 0.16 / 0.11 | 36.4 | 0.79 | mit |
| `ir_outdoor_023` | Outside Streets Of Somerville | 0.12 | 0.11 / 0.12 / 0.12 / 0.11 | 56.6 | 0.92 | mit |
| `ir_outdoor_024` | Outside Streets Of Boston | 0.12 | 0.12 / 0.14 / 0.09 / 0.05 | 44.0 | 0.36 | mit |
| `ir_outdoor_025` | Outside MITCampus | 0.13 | 0.11 / 0.13 / 0.05 / 0.09 | 38.4 | 0.69 | mit |
| `ir_outdoor_026` | Outside MITCampus | 0.13 | 0.1 / 0.11 / 0.07 / 0.11 | 46.4 | 1.0 | mit |
| `ir_outdoor_027` | Outside Streets Of Cambridge | 0.21 | 0.18 / 0.21 / 0.21 / 0.11 | 26.2 | 0.52 | mit |
| `ir_outdoor_028` | Outside Streets Of Somerville | 0.12 | 0.11 / 0.11 / 0.09 / 0.04 | 196.4 | 0.36 | mit |
| `ir_outdoor_029` | Outside MITCampus | 0.12 | 0.1 / 0.11 / 0.13 / 0.11 | 47.1 | 1.0 | mit |
| `ir_outdoor_030` | Outside Streets Of Cambridge | 0.13 | 0.12 / 0.08 / 0.11 / 0.12 | 196.2 | 1.5 | mit |
| `ir_outdoor_031` | Outside Playground | 0.16 | 0.08 / 0.09 / 0.16 / 0.17 | 33.8 | 1.89 | mit |
| `ir_outdoor_032` | Outside MITCampus | 0.12 | 0.1 / 0.12 / 0.05 / 0.07 | 45.2 | 0.58 | mit |
| `ir_outdoor_033` | Outside Streets Ofcambridge | 0.19 | 0.19 / 0.18 / 0.2 / 0.17 | 26.0 | 0.94 | mit |
| `ir_outdoor_034` | Outside Bike Path | 0.22 | 0.19 / 0.23 / 0.24 / 0.24 | 25.4 | 1.04 | mit |
| `ir_outdoor_035` | Outside Bike Path | 0.15 | 0.11 / 0.17 / 0.17 / 0.13 | 34.7 | 0.76 | mit |
| `ir_outdoor_036` | Parking Lot | 0.15 | 0.13 / 0.12 / 0.12 / 0.08 | 35.2 | 0.67 | mit |
| `ir_outdoor_037` | Outside Field | 0.08 | 0.09 / 0.07 / 0.08 / 0.06 | 65.5 | 0.86 | mit |
| `ir_outdoor_038` | Outside Soccer Field | 0.08 | 0.07 / 0.09 / 0.05 / 0.04 | 61.9 | 0.44 | mit |
| `ir_outdoor_039` | Outside Streets Of Cambridge | 0.12 | 0.12 / 0.14 / 0.04 / 0.02 | 41.6 | 0.14 | mit |
| `ir_outdoor_040` | Outside Gravel Path Through Forest | 0.12 | 0.11 / 0.09 / 0.12 / 0.12 | 196.9 | 1.33 | mit |
| `ir_outdoor_041` | Outside Suburban Driveway | 0.11 | 0.15 / 0.1 / 0.1 / 0.06 | 44.8 | 0.6 | mit |
| `ir_outdoor_042` | Outside Suburban Frony Yard | 0.16 | 0.06 / 0.08 / 0.14 / 0.16 | 31.0 | 2.0 | mit |
| `ir_outdoor_043` | Outside Doorstep Of House In Cambridge | 0.81 | 0.16 / 0.22 / 0.22 / 0.21 | 21.0 | 0.95 | mit |
| `ir_outdoor_044` | Outside Streets Of Somerville | 0.48 | 0.46 / 0.54 / 0.44 / 0.29 | 13.8 | 0.54 | mit |
| `ir_outdoor_045` | Outside Forest | 0.15 | 0.18 / 0.13 / 0.15 / 0.19 | 33.4 | 1.46 | mit |
| `ir_outdoor_046` | Outside Forest | 0.14 | 0.17 / 0.1 / 0.16 / 0.15 | 37.3 | 1.5 | mit |
| `ir_outdoor_047` | Outside Forest | 0.14 | 0.14 / 0.15 / 0.16 / 0.17 | 36.2 | 1.13 | mit |
| `ir_outdoor_048` | Outside Forest | 0.2 | 0.18 / 0.15 / 0.22 / 0.21 | 26.7 | 1.4 | mit |
| `ir_outdoor_049` | Outside Forest | 0.18 | 0.16 / 0.16 / 0.2 / 0.2 | 29.6 | 1.25 | mit |
| `ir_outdoor_050` | Outside Forest | 0.13 | 0.12 / 0.14 / 0.13 / 0.14 | 42.6 | 1.0 | mit |
| `ir_outdoor_051` | Outside Forest | 0.13 | 0.13 / 0.15 / 0.13 / 0.16 | 37.8 | 1.07 | mit |
| `ir_outdoor_052` | Outside Streets Of Somerville | 0.08 | 0.07 / 0.08 / 0.07 / 0.07 | 44.7 | 0.88 | mit |
| `ir_outdoor_053` | Outside Streets Of Cambridge | 0.17 | 0.18 / 0.14 / 0.17 / 0.09 | 30.8 | 0.64 | mit |
| `ir_outdoor_054` | Outside Streets Ofcambridge | 0.12 | 0.09 / 0.12 / 0.07 / 0.05 | 50.1 | 0.42 | mit |
| `ir_outdoor_055` | Streets Of Boston | 0.24 | 0.3 / 0.25 / 0.24 / 0.15 | 23.9 | 0.6 | mit |
| `ir_outdoor_056` | Streets Of Cambridge | 0.1 | 0.1 / 0.1 / 0.09 / 0.08 | 52.2 | 0.8 | mit |
| `ir_outdoor_057` | Streets Ofcambridge | 0.18 | 0.12 / 0.18 / 0.19 / 0.09 | 23.8 | 0.5 | mit |
| `ir_outdoor_058` | Streets Of Cambridge | 0.16 | 0.12 / 0.14 / 0.13 / 0.1 | 33.4 | 0.71 | mit |
| `ir_outdoor_059` | Streets Ofcambridge | 0.14 | 0.13 / 0.13 / 0.1 / 0.09 | 45.0 | 0.69 | mit |
| `ir_outdoor_060` | Streets Of Cambridge | 0.14 | 0.07 / 0.1 / 0.05 / 0.04 | 48.4 | 0.4 | mit |
| `ir_outdoor_061` | Streets Of Boston | 0.11 | 0.08 / 0.12 / 0.12 / 0.05 | 44.0 | 0.42 | mit |
| `ir_outdoor_062` | Streets Of Cambridge | 0.12 | 0.11 / 0.11 / 0.11 / 0.06 | 52.6 | 0.55 | mit |
| `ir_outdoor_063` | Outside Parking Lot | 0.11 | 0.08 / 0.12 / 0.11 / 0.09 | 196.9 | 0.75 | mit |
| `ir_outdoor_064` | Outside MITCampus | 0.24 | 0.25 / 0.25 / 0.22 / 0.2 | 20.1 | 0.8 | mit |
| `ir_outdoor_065` | Suburban Backyard | 0.29 | 0.29 / 0.31 / 0.32 / 0.32 | 16.5 | 1.03 | mit |
| `ir_outdoor_066` | Outside Field | 0.1 | 0.14 / 0.09 / 0.05 / 0.03 | 42.4 | 0.33 | mit |
| `ir_outdoor_067` | Outside Streets Of Cambridge | 0.14 | 0.09 / 0.12 / 0.13 / 0.14 | 38.5 | 1.17 | mit |
| `ir_outdoor_068` | Outside In Tram Stop Rain Shelter | 0.41 | 0.42 / 0.43 / 0.36 / 0.35 | 13.8 | 0.81 | mit |
| `ir_outdoor_069` | Byron Glacier | 0.24 | 0.17 / 0.25 / 0.27 / 0.23 | 27.9 | 0.92 | echothief |
| `ir_outdoor_070` | Cliff Of The Dawn | 0.17 | 0.18 / 0.17 / 0.14 / 0.12 | 28.2 | 0.71 | echothief |
| `ir_outdoor_071` | Devils Punchbowl | 0.65 | 0.71 / 0.62 / 0.61 / 0.5 | 12.1 | 0.81 | echothief |
| `ir_outdoor_072` | Divorce Beach | 0.92 | 0.76 / 0.96 / 0.81 / 1.08 | 12.3 | 1.13 | echothief |
| `ir_outdoor_073` | Fat Mans Misery | 0.27 | 0.25 / 0.19 / 0.17 / 0.16 | 20.5 | 0.84 | echothief |
| `ir_outdoor_074` | Fat Mans Squeeze | 0.32 | 0.37 / 0.35 / 0.36 / 0.26 | 25.3 | 0.74 | echothief |
| `ir_outdoor_075` | Isla Mujeres Cave | 0.13 | 0.16 / 0.1 / 0.08 / 0.06 | 35.0 | 0.6 | echothief |
| `ir_outdoor_076` | Purgatory Chasm | 0.43 | 0.27 / 0.4 / 0.45 / 0.49 | 14.7 | 1.22 | echothief |
| `ir_outdoor_077` | Stanley Park Cliffs | 0.26 | 0.25 / 0.25 / 0.24 / 0.23 | 22.1 | 0.92 | echothief |
| `ir_outdoor_078` | The Slot | 0.42 | 0.44 / 0.36 / 0.31 / 0.49 | 11.8 | 1.36 | echothief |
| `ir_outdoor_079` | Woodruff Lane | 0.14 | 0.07 / 0.16 / 0.16 / 0.25 | 36.9 | 1.56 | echothief |
| `ir_outdoor_080` | Cedar Creek Winery | 1.94 | 2.53 / 2.0 / 1.81 / 1.66 | 0.4 | 0.83 | echothief |
| `ir_outdoor_081` | Red Bridge | 0.49 | 0.58 / 0.55 / 0.44 / 0.37 | 12.8 | 0.67 | echothief |
| `ir_outdoor_082` | Seward Waterfront Park | 1.97 | 1.82 / 1.97 / 1.91 / 1.68 | -0.1 | 0.85 | echothief |

## public — кафе, магазин

| Код | Место | RT60, с | 125 / 500 / 2к / 8к | C80 | Яркость | Источник |
|---|---|---|---|---|---|---|
| `ir_public_001` | Bar Large Sports Bar | 0.37 | 0.41 / 0.33 / 0.32 / 0.23 | 15.3 | 0.7 | mit |
| `ir_public_002` | Bar Irish Pub | 0.37 | 0.17 / 0.35 / 0.25 / 0.13 | 17.8 | 0.37 | mit |
| `ir_public_003` | Super Market | 0.56 | 0.62 / 0.46 / 0.46 / 0.26 | 15.8 | 0.57 | mit |
| `ir_public_004` | Cafeteria | 0.8 | 0.78 / 0.81 / 0.79 / 0.77 | 6.5 | 0.95 | mit |
| `ir_public_005` | Bar | 0.6 | 0.6 / 0.62 / 0.59 / 0.59 | 11.4 | 0.95 | mit |
| `ir_public_006` | Supermarket | 0.38 | 0.31 / 0.39 / 0.39 / 0.33 | 16.6 | 0.85 | mit |
| `ir_public_007` | Bar | 0.27 | 0.26 / 0.27 / 0.26 / 0.26 | 11.1 | 0.96 | mit |
| `ir_public_008` | Bar | 0.39 | 0.3 / 0.4 / 0.24 / 0.14 | 16.6 | 0.35 | mit |
| `ir_public_009` | Bar | 0.41 | 0.47 / 0.34 / 0.38 / 0.35 | 15.0 | 1.03 | mit |
| `ir_public_010` | Bar | 0.21 | 0.13 / 0.16 / 0.23 / 0.21 | 12.9 | 1.31 | mit |
| `ir_public_011` | Bar | 0.31 | 0.25 / 0.3 / 0.32 / 0.25 | 14.5 | 0.83 | mit |
| `ir_public_012` | Art Gallery | 0.75 | 1.02 / 0.61 / 0.72 / 0.5 | 9.2 | 0.82 | mit |
| `ir_public_013` | Bar | 0.58 | 0.61 / 0.49 / 0.53 / 0.32 | 11.0 | 0.65 | mit |
| `ir_public_014` | Restaurant | 0.37 | 0.46 / 0.32 / 0.23 / 0.2 | 18.4 | 0.62 | mit |
| `ir_public_015` | Coffee Shop | 0.58 | 0.52 / 0.63 / 0.59 / 0.44 | 11.4 | 0.7 | mit |
| `ir_public_016` | Bookstore | 0.4 | 0.62 / 0.3 / 0.27 / 0.25 | 18.6 | 0.83 | mit |
| `ir_public_017` | Ice Cream Parlor | 0.34 | 0.29 / 0.36 / 0.33 / 0.28 | 15.0 | 0.78 | mit |
| `ir_public_018` | Restaurant | 0.31 | 0.35 / 0.29 / 0.29 / 0.26 | 12.9 | 0.9 | mit |
| `ir_public_019` | Super Market | 0.3 | 0.34 / 0.32 / 0.29 / 0.28 | 20.5 | 0.88 | mit |
| `ir_public_020` | Coffee Shop | 0.29 | 0.31 / 0.28 / 0.28 / 0.28 | 17.7 | 1.0 | mit |
| `ir_public_021` | Wine Bar | 0.4 | 0.52 / 0.35 / 0.39 / 0.3 | 15.1 | 0.86 | mit |
| `ir_public_022` | Bar | 0.66 | 0.83 / 0.64 / 0.49 / 0.35 | 11.3 | 0.55 | mit |
| `ir_public_023` | Supermarket | 0.27 | 0.2 / 0.23 / 0.28 / 0.26 | 23.7 | 1.13 | mit |
| `ir_public_024` | Supermarket | 2.72 | 1.74 / 2.83 / 0.41 / 0.33 | 10.9 | 0.12 | mit |
| `ir_public_025` | Supermarket | 0.87 | 0.42 / 0.86 / 0.93 / 0.76 | 11.2 | 0.88 | mit |
| `ir_public_026` | Restaurant | 0.5 | 0.46 / 0.5 / 0.29 / 0.32 | 13.8 | 0.64 | mit |
| `ir_public_027` | Toy Store | 0.75 | 0.57 / 0.16 / 0.21 / 0.17 | 15.4 | 1.06 | mit |
| `ir_public_028` | Samdwich Shop | 0.47 | 0.28 / 0.21 / 0.24 / 0.21 | 18.4 | 1.0 | mit |
| `ir_public_029` | Fast Food Restaurant | 0.28 | 0.22 / 0.26 / 0.28 / 0.28 | 18.5 | 1.08 | mit |
| `ir_public_030` | Art Gallery | 0.44 | 0.41 / 0.36 / 0.46 / 0.43 | 11.9 | 1.19 | mit |
| `ir_public_031` | Department Store | 0.89 | 0.77 / 0.73 / 0.76 / 0.61 | 10.7 | 0.84 | mit |
| `ir_public_032` | Restaurant | 0.21 | 0.26 / 0.18 / 0.2 / 0.2 | 10.8 | 1.11 | mit |
| `ir_public_033` | Bar | 0.16 | 0.15 / 0.17 / 0.17 / 0.15 | 19.3 | 0.88 | mit |
| `ir_public_034` | Ice Cream Parlor | 0.42 | 0.49 / 0.45 / 0.36 / 0.28 | 16.3 | 0.62 | mit |
| `ir_public_035` | Bar | 0.51 | 0.54 / 0.48 / 0.24 / 0.16 | 11.8 | 0.33 | mit |
| `ir_public_036` | Bar | 0.5 | 0.18 / 0.46 / 0.46 / 0.37 | 11.1 | 0.8 | mit |
| `ir_public_037` | Bar | 0.25 | 0.23 / 0.25 / 0.22 / 0.26 | 20.0 | 1.04 | mit |
| `ir_public_038` | Fast Food Restaurant | 0.69 | 0.9 / 0.7 / 0.48 / 0.32 | 9.9 | 0.46 | mit |
| `ir_public_039` | Dry Cleaners | 0.6 | 0.44 / 0.59 / 0.59 / 0.49 | 10.1 | 0.83 | mit |
| `ir_public_040` | Pizzeria | 0.2 | 0.32 / 0.19 / 0.12 / 0.1 | 25.4 | 0.53 | mit |
| `ir_public_041` | Sandwich Shop | 0.66 | 0.36 / 0.61 / 0.69 / 0.64 | 10.7 | 1.05 | mit |
| `ir_public_042` | Pizzeria | 0.71 | 1.0 / 0.47 / 0.38 / 0.35 | 14.3 | 0.74 | mit |
| `ir_public_043` | Bar Monsieur Ricard | 0.74 | 0.72 / 0.71 / 0.79 / 0.56 | 7.9 | 0.79 | echothief |
| `ir_public_044` | Pabellon Cultural De La Republica | 2.6 | 2.51 / 2.46 / 2.16 / 3.09 | 1.9 | 1.26 | echothief |

## space — прочее

| Код | Место | RT60, с | 125 / 500 / 2к / 8к | C80 | Яркость | Источник |
|---|---|---|---|---|---|---|
| `ir_space_001` | Hospital Examination Room | 0.36 | 0.33 / 0.38 / 0.37 / 0.34 | 13.6 | 0.89 | mit |
| `ir_space_002` | Home Exercise Room | 0.39 | 0.39 / 0.43 / 0.36 / 0.32 | 15.3 | 0.74 | mit |
| `ir_space_003` | 2nd Floor Balcony Of Wooden House | 0.14 | 0.11 / 0.09 / 0.07 / 0.1 | 42.1 | 1.11 | mit |
| `ir_space_004` | Supermerket | 0.73 | 0.62 / 0.82 / 0.68 / 0.44 | 12.3 | 0.54 | mit |
| `ir_space_005` | Hospital Waiting Room | 0.98 | 0.52 / 1.0 / 0.96 / 0.69 | 5.1 | 0.69 | mit |
| `ir_space_006` | Offixe | 0.36 | 0.4 / 0.33 / 0.32 / 0.35 | 17.3 | 1.06 | mit |
| `ir_space_007` | Billiards Room | 0.7 | 0.78 / 0.76 / 0.69 / 0.53 | 6.6 | 0.7 | mit |
| `ir_space_008` | Academic Quadrangle | 2.14 | 2.52 / 1.93 / 1.92 / 2.66 | 1.3 | 1.38 | echothief |
| `ir_space_009` | Amaranth | 0.9 | 0.74 / 0.71 / 0.81 / 1.28 | 13.7 | 1.8 | echothief |
| `ir_space_010` | CPMC264 | 1.1 | 1.14 / 1.04 / 1.12 / 0.9 | 3.9 | 0.87 | echothief |
| `ir_space_011` | Castillo De Los Tres Reyes Del Morro | 0.35 | 0.33 / 0.33 / 0.33 / 0.37 | 12.2 | 1.12 | echothief |
| `ir_space_012` | Castillo De Los Tres Reyes Del Morro Arch | 0.55 | 0.51 / 0.53 / 0.42 / 0.61 | 7.8 | 1.15 | echothief |
| `ir_space_013` | Castillo De Los Tres Reyes Del Morro Courtyard | 0.67 | 0.63 / 0.59 / 0.6 / 0.97 | 3.6 | 1.64 | echothief |
| `ir_space_014` | Castillo De Los Tres Reyes Del Morro Salas De Exposicion | 1.46 | 1.37 / 1.2 / 0.85 / 0.47 | 5.2 | 0.39 | echothief |
| `ir_space_015` | Fortaleza De San Carlos De La Cabana  | 0.89 | 0.76 / 0.61 / 0.57 / 0.91 | 6.6 | 1.49 | echothief |
| `ir_space_016` | Four Points Room270 | 0.34 | 0.36 / 0.36 / 0.3 / 0.29 | 14.6 | 0.81 | echothief |
| `ir_space_017` | Hartwell Tavern | 0.45 | 0.5 / 0.43 / 0.43 / 0.45 | 11.9 | 1.05 | echothief |
| `ir_space_018` | Hawxhurst | 0.49 | 0.36 / 0.48 / 0.5 / 0.45 | 11.0 | 0.94 | echothief |
| `ir_space_019` | Mills Art Museum | 0.88 | 0.79 / 0.85 / 0.83 / 0.97 | 6.4 | 1.14 | echothief |
| `ir_space_020` | Pabst Brewery | 0.66 | 0.68 / 0.64 / 0.61 / 0.57 | 13.9 | 0.89 | echothief |
| `ir_space_021` | Quadracci Pavilion | 0.84 | 0.9 / 0.72 / 0.6 / 0.93 | 13.6 | 1.29 | echothief |
| `ir_space_022` | Steinman Foundation Recording Suite | 0.82 | 0.94 / 0.82 / 0.78 / 0.79 | 6.6 | 0.96 | echothief |
| `ir_space_023` | Storage Tank No7 | 0.6 | 0.54 / 0.64 / 0.51 / 0.33 | 15.1 | 0.52 | echothief |
| `ir_space_024` | Wangenheim Rare Books Room | 0.54 | 0.67 / 0.51 / 0.52 / 0.5 | 12.7 | 0.98 | echothief |
| `ir_space_025` | Cranbrook Art Museum | 1.17 | 1.13 / 1.02 / 1.05 / 1.72 | 2.4 | 1.69 | echothief |
| `ir_space_026` | Hale Holistic Yoga Studio | 1.51 | 1.56 / 1.52 / 1.52 / 1.21 | 1.3 | 0.8 | echothief |
| `ir_space_027` | Natatorium | 2.22 | 2.09 / 2.2 / 2.19 / 2.22 | -1.2 | 1.01 | echothief |
| `ir_space_028` | Outback Climbing Center | 1.48 | 1.65 / 1.5 / 1.45 / 1.35 | 0.7 | 0.9 | echothief |
| `ir_space_029` | Racquetball Court | 2.91 | 2.95 / 3.06 / 2.97 / 2.37 | -2.5 | 0.77 | echothief |
| `ir_space_030` | Sleeping Giant Tower | 0.78 | 0.84 / 0.78 / 0.7 / 0.65 | 6.0 | 0.83 | echothief |
| `ir_space_031` | Biomedical Sciences | 0.99 | 0.82 / 0.51 / 0.59 / 0.98 | 6.0 | 1.92 | echothief |
| `ir_space_032` | Carpenter Center | 1.87 | 2.01 / 1.92 / 1.62 / 1.79 | 4.1 | 0.93 | echothief |
| `ir_space_033` | Humanities Social Sciences Courtyard | 0.87 | 1.36 / 0.84 / 0.54 / 0.55 | 11.1 | 0.65 | echothief |
| `ir_space_034` | Natural Sciences | 0.89 | 1.42 / 0.96 / 0.55 / 0.42 | 8.7 | 0.44 | echothief |

## stair — лестница

| Код | Место | RT60, с | 125 / 500 / 2к / 8к | C80 | Яркость | Источник |
|---|---|---|---|---|---|---|
| `ir_stair_001` | Stairwell Elementray School | 0.62 | 0.64 / 0.49 / 0.41 / 0.37 | 13.1 | 0.76 | mit |
| `ir_stair_002` | Stairwell | 1.25 | 1.13 / 1.26 / 1.1 / 0.89 | 3.9 | 0.71 | mit |
| `ir_stair_003` | Stairwell | 1.85 | 2.33 / 1.89 / 1.19 / 0.62 | 3.6 | 0.33 | mit |
| `ir_stair_004` | 3000CStreet Garage Stairwell | 2.9 | 3.04 / 2.98 / 2.72 / 1.38 | -1.9 | 0.46 | echothief |
| `ir_stair_005` | CCRMAStairwell | 2.29 | 2.4 / 2.5 / 2.04 / 1.56 | -2.8 | 0.62 | echothief |
| `ir_stair_006` | CPMCNorth Stairwell | 2.45 | 2.17 / 2.47 / 2.29 / 1.72 | -3.6 | 0.7 | echothief |
| `ir_stair_007` | Convention Center Steps | 0.63 | 0.49 / 0.7 / 0.44 / 0.43 | 8.8 | 0.61 | echothief |
| `ir_stair_008` | Exercise And Nutrition Sciences | 1.36 | 1.44 / 1.28 / 1.26 / 1.35 | 3.0 | 1.05 | echothief |
| `ir_stair_009` | Strathcona Stairwell Mc Gill | 2.22 | 2.3 / 2.25 / 2.18 / 1.81 | 1.3 | 0.8 | echothief |
| `ir_stair_010` | Transit Center | 1.45 | 1.6 / 1.41 / 1.27 / 1.38 | 2.3 | 0.98 | echothief |

## tunnel — тоннель, переход, паркинг

| Код | Место | RT60, с | 125 / 500 / 2к / 8к | C80 | Яркость | Источник |
|---|---|---|---|---|---|---|
| `ir_tunnel_001` | Suburban Garage | 1.2 | 0.89 / 1.25 / 1.22 / 0.87 | 1.9 | 0.7 | mit |
| `ir_tunnel_002` | Subway Station Park Street Boston | 1.79 | 1.89 / 1.39 / 0.69 / 0.46 | 3.2 | 0.33 | mit |
| `ir_tunnel_003` | Subway Station Central Square Cambridge | 0.63 | 0.67 / 0.58 / 0.58 / 0.36 | 7.9 | 0.62 | mit |
| `ir_tunnel_004` | 5Underpass Valencia | 1.8 | 1.89 / 1.77 / 1.07 / 1.49 | 6.8 | 0.84 | echothief |
| `ir_tunnel_005` | Arroyo Ensenada | 0.55 | 0.84 / 0.63 / 0.45 / 0.33 | 15.5 | 0.52 | echothief |
| `ir_tunnel_006` | Avenue52Underpass LARiver | 2.14 | 1.93 / 1.69 / 2.12 / 2.24 | 3.1 | 1.33 | echothief |
| `ir_tunnel_007` | Avenue60Underpass LARiver | 1.85 | 1.73 / 1.63 / 1.66 / 1.75 | 4.5 | 1.07 | echothief |
| `ir_tunnel_008` | Boulevard Rosemont Underpass | 0.96 | 0.99 / 0.96 / 0.9 / 0.97 | 8.9 | 1.01 | echothief |
| `ir_tunnel_009` | Cariboo Rd Under Gaglardi Way | 2.19 | 2.18 / 2.2 / 1.86 / 1.98 | 2.8 | 0.9 | echothief |
| `ir_tunnel_010` | Cleft Ridge Arch | 1.91 | 1.81 / 1.8 / 1.67 / 2.15 | 3.7 | 1.19 | echothief |
| `ir_tunnel_011` | Commerical&5Underpass | 1.28 | 1.32 / 1.32 / 0.85 / 0.55 | 6.6 | 0.42 | echothief |
| `ir_tunnel_012` | Dipway Arch | 1.22 | 1.3 / 1.18 / 0.99 / 1.34 | 4.8 | 1.14 | echothief |
| `ir_tunnel_013` | Echo Bridge | 4.31 | 4.85 / 3.75 / 3.54 / 4.77 | -1.3 | 1.27 | echothief |
| `ir_tunnel_014` | Fish Creek Trestle Bridge | 0.51 | 0.56 / 0.52 / 0.42 / 0.3 | 16.4 | 0.58 | echothief |
| `ir_tunnel_015` | Fremont Troll | 1.48 | 1.88 / 1.49 / 1.05 / 1.39 | 8.5 | 0.93 | echothief |
| `ir_tunnel_016` | Hopkins Drive Underpass | 1.95 | 2.12 / 1.87 / 1.11 / 2.09 | 3.7 | 1.12 | echothief |
| `ir_tunnel_017` | JFKUnderpass | 2.14 | 2.27 / 1.87 / 1.74 / 2.3 | 0.5 | 1.23 | echothief |
| `ir_tunnel_018` | Lions Gate Bridge | 1.09 | 1.06 / 1.12 / 0.73 / 0.88 | 10.6 | 0.79 | echothief |
| `ir_tunnel_019` | Old South Bridge | 1.59 | 1.6 / 1.15 / 1.24 / 1.73 | 4.1 | 1.5 | echothief |
| `ir_tunnel_020` | River Mountains Loop Trail Aqueduct | 2.14 | 2.1 / 1.95 / 1.97 / 2.32 | 6.6 | 1.19 | echothief |
| `ir_tunnel_021` | Stanley Park Causeway | 2.25 | 2.54 / 2.08 / 2.03 / 2.33 | 2.5 | 1.12 | echothief |
| `ir_tunnel_022` | Stanley Park Drive Underpass | 1.68 | 1.77 / 1.58 / 1.21 / 1.85 | 2.4 | 1.17 | echothief |
| `ir_tunnel_023` | Switzer St Under EHarbor Dr | 1.51 | 1.76 / 1.18 / 0.75 / 0.56 | 6.7 | 0.47 | echothief |
| `ir_tunnel_024` | Telephone Wash | 1.0 | 0.92 / 0.84 / 0.71 / 0.99 | 6.0 | 1.18 | echothief |
| `ir_tunnel_025` | Walkway Under ECampus Dr | 2.1 | 1.95 / 1.69 / 1.57 / 2.17 | 6.2 | 1.28 | echothief |
| `ir_tunnel_026` | Waterplace Park | 1.62 | 1.75 / 1.5 / 1.47 / 1.88 | 0.7 | 1.25 | echothief |
| `ir_tunnel_027` | Batcave | 0.93 | 0.89 / 0.81 / 0.65 / 1.06 | 5.9 | 1.31 | echothief |
| `ir_tunnel_028` | Battery Benson | 1.83 | 2.29 / 1.86 / 1.39 / 1.02 | 1.2 | 0.55 | echothief |
| `ir_tunnel_029` | Battery Brannan | 3.06 | 3.07 / 2.77 / 2.3 / 2.21 | -4.8 | 0.8 | echothief |
| `ir_tunnel_030` | Battery Powell | 1.73 | 1.9 / 1.33 / 1.61 / 1.78 | 3.4 | 1.34 | echothief |
| `ir_tunnel_031` | Battery Quarles | 2.53 | 2.55 / 2.43 / 1.51 / 0.94 | 2.2 | 0.39 | echothief |
| `ir_tunnel_032` | Battery Randol | 2.61 | 2.67 / 2.52 / 1.57 / 1.02 | -1.4 | 0.4 | echothief |
| `ir_tunnel_033` | Battery Tolles | 0.91 | 0.77 / 0.71 / 0.86 / 1.19 | 6.8 | 1.68 | echothief |
| `ir_tunnel_034` | Cathedral Room | 1.02 | 1.21 / 1.05 / 0.94 / 0.7 | 5.1 | 0.67 | echothief |
| `ir_tunnel_035` | Discovery Room | 0.69 | 0.71 / 0.7 / 0.67 / 0.59 | 5.8 | 0.84 | echothief |
| `ir_tunnel_036` | Drainage Tunnel | 2.77 | 2.95 / 2.76 / 2.27 / 2.62 | 4.6 | 0.95 | echothief |
| `ir_tunnel_037` | Fort Worden Pillbox | 0.91 | 1.13 / 0.82 / 0.51 / 0.48 | 8.3 | 0.59 | echothief |
| `ir_tunnel_038` | Fort Worden Tunnel | 2.01 | 2.09 / 1.96 / 0.89 / 1.48 | 5.7 | 0.76 | echothief |
| `ir_tunnel_039` | Harbor Entrance Control Post | 2.18 | 2.35 / 1.7 / 1.55 / 1.98 | 4.2 | 1.16 | echothief |
| `ir_tunnel_040` | Lake Merritt BART | 0.95 | 1.02 / 0.99 / 0.92 / 0.83 | 8.7 | 0.84 | echothief |
| `ir_tunnel_041` | Lawrence Welk Cave | 0.26 | 0.24 / 0.27 / 0.25 / 0.26 | 17.4 | 0.96 | echothief |
| `ir_tunnel_042` | Nancy Lake Tunnel | 1.84 | 2.28 / 1.87 / 1.54 / 0.86 | 0.8 | 0.46 | echothief |
| `ir_tunnel_043` | Port Townsend Skatepark | 0.58 | 0.46 / 0.34 / 0.3 / 0.91 | 19.8 | 2.68 | echothief |
| `ir_tunnel_044` | Portage Creek Tunnel | 3.32 | 3.18 / 3.29 / 3.14 / 3.64 | -2.7 | 1.11 | echothief |
| `ir_tunnel_045` | Qasgiq | 0.74 | 0.89 / 0.58 / 0.38 / 0.28 | 9.5 | 0.48 | echothief |
| `ir_tunnel_046` | Salton Sea Drainage Pipe | 1.69 | 1.95 / 1.58 / 0.66 / 0.57 | 6.8 | 0.36 | echothief |
| `ir_tunnel_047` | Square Victoria Dome | 3.4 | 3.88 / 3.25 / 2.76 / 2.98 | -6.4 | 0.92 | echothief |
| `ir_tunnel_048` | Tijuana Aqueduct Tunnel | 1.61 | 1.67 / 1.45 / 1.08 / 1.93 | 3.0 | 1.33 | echothief |
| `ir_tunnel_049` | Tony Knowles Coastal Trail Tunnel | 2.1 | 2.34 / 2.06 / 1.77 / 1.12 | -0.3 | 0.54 | echothief |
| `ir_tunnel_050` | Tunnel To Heaven | 1.42 | 1.68 / 1.15 / 0.81 / 1.69 | 8.4 | 1.47 | echothief |
| `ir_tunnel_051` | Tunnel To Hell | 2.18 | 2.5 / 2.0 / 1.06 / 0.72 | 6.5 | 0.36 | echothief |

## vehicle — транспорт

| Код | Место | RT60, с | 125 / 500 / 2к / 8к | C80 | Яркость | Источник |
|---|---|---|---|---|---|---|
| `ir_vehicle_001` | Car | 0.13 | 0.28 / 0.1 / 0.06 / 0.06 | 36.8 | 0.6 | mit |
| `ir_vehicle_002` | Train Boston TRed Line | 1.35 | 1.02 / 1.08 / 0.48 / 0.36 | 0.3 | 0.33 | mit |
| `ir_vehicle_003` | Car | 0.31 | 0.33 / 0.11 / 0.06 / 0.05 | 24.7 | 0.45 | mit |
| `ir_vehicle_004` | Train Boston TOrange Line | 1.89 | 0.42 / 0.35 / 0.21 / 0.14 | 17.3 | 0.4 | mit |
| `ir_vehicle_005` | Train Boston TGreenline | 0.46 | 0.49 / 0.37 / 0.29 / 0.25 | 15.7 | 0.68 | mit |
