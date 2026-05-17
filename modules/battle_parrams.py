import numpy as np

BATTLE_PARAMS = [
    {
        "click_point": (0.5009041591320073, 0.4655257696855919),
        "left_mode": True,
        "distance": 400,
        "ratio":"0/4"
    },
    {
        "click_point": (0.4972875226039783, 0.6813644290453644),
        "left_mode": True,
        "distance": 900,
        "ratio":"0/4"
    },
    {
        "click_point": (0.49909584086799275, 0.9002008475629115),
        "left_mode": True,
        "distance": 1500,
        "ratio":"0/4"
    },
    {
        "click_point": (0.45317444464302603, 0.4497716894977169),
        "left_mode": True,
        "distance": 400,
        "ratio":"1/4"
    },
    {
        "click_point": (0.40772611150243376, 0.6529680365296804),
        "left_mode": True,
        "distance": 900,
        "ratio":"1/4"
    },
    {
        "click_point": (0.36640944501098627, 0.860730593607306),
        "left_mode": True,
        "distance": 1500,
        "ratio":"1/4"
    },
    {
        "click_point": (0.41048055593519694, 0.4132420091324201),
        "left_mode": True,
        "distance": 400,
        "ratio":"2/4"
    },
    {
        "click_point": (0.32509277851953866, 0.5730593607305936),
        "left_mode": True,
        "distance": 900,
        "ratio":"2/4"
    },
    {
        "click_point": (0.24383666775302518, 0.7465753424657534),
        "left_mode": True,
        "distance": 1500,
        "ratio":"2/4"
    },
    {
        "click_point": (0.3833634719710669, 0.3516109216901564),
        "left_mode": True,
        "distance": 400,
        "ratio":"3/4"
    },
    {
        "click_point": (0.27124773960216997, 0.456532492212268),
        "left_mode": True,
        "distance": 900,
        "ratio":"3/4"
    },
    {
        "click_point": (0.15913200723327306, 0.5704473402077035),
        "left_mode": True,
        "distance": 1500,
        "ratio":"3/4"
    },
    {
        "click_point": (0.36528028933092227, 0.24069383285249552),
        "left_mode": True,
        "distance": 400,
        "ratio":"4/4"
    },
    {
        "click_point": (0.23508137432188064, 0.24668935116804475),
        "left_mode": True,
        "distance": 900,
        "ratio":"4/4"
    },
    {
        "click_point": (0.10488245931283906, 0.24069383285249552),
        "left_mode": True,
        "distance": 1500,
        "ratio":"4/4"
    },
    
    {
        "click_point": (0.5426938887078291, 0.4452054794520548),
        "left_mode": False,
        "distance": 400,
        "ratio":"1/4"
    },
    {
        "click_point": (0.5881422218484215, 0.6575342465753424),
        "left_mode": False,
        "distance": 900,
        "ratio":"1/4"
    },
    {
        "click_point": (0.6322133327726321, 0.860730593607306),
        "left_mode": False,
        "distance": 1500,
        "ratio":"1/4"
    },
    {
        "click_point": (0.5826333329828951, 0.4063926940639269),
        "left_mode": False,
        "distance": 400,
        "ratio":"2/4"
    },
    {
        "click_point": (0.6652666659657902, 0.5821917808219178),
        "left_mode": False,
        "distance": 900,
        "ratio":"2/4"
    },
    {
        "click_point": (0.7506544433814485, 0.7465753424657534),
        "left_mode": False,
        "distance": 1500,
        "ratio":"2/4"
    },
    {
        "click_point": (0.6112115732368897, 0.354608680847931),
        "left_mode": False,
        "distance": 400,
        "ratio":"3/4"
    },
    {
        "click_point": (0.7269439421338155, 0.4655257696855919),
        "left_mode": False,
        "distance": 900,
        "ratio":"3/4"
    },
    {
        "click_point": (0.8426763110307414, 0.5674495810499289),
        "left_mode": False,
        "distance": 1500,
        "ratio":"3/4"
    },
    {
        "click_point": (0.6329113924050633, 0.24369159201027013),
        "left_mode": False,
        "distance": 400,
        "ratio":"4/4"
    },
    {
        "click_point": (0.7631103074141049, 0.24668935116804475),
        "left_mode": False,
        "distance": 900,
        "ratio":"4/4"
    },
    {
        "click_point": (0.895117540687161, 0.24069383285249552),
        "left_mode": False,
        "distance": 1500,
        "ratio":"4/4"
    },
    
]

SIGHT_APERTURES = {
    "1500-0/4-300": 1,
    "1500-0/4-400": 1,
    "1500-0/4-500": 2,
    "1500-1/4-300": 2,
    "1500-1/4-400": 3,
    "1500-1/4-500": 3,
    "1500-2/4-300": 4,
    "1500-2/4-400": 5,
    "1500-2/4-500": 6,
    "1500-3/4-300": 7,
    "1500-3/4-400": 8,
    "1500-3/4-500": 9,
    "1500-4/4-300": 10,
    "1500-4/4-400": 11,
    "1500-4/4-500": 12,

    "900-0/4-300": 1,
    "900-0/4-400": 1,
    "900-0/4-500": 2,
    "900-1/4-300": 2,
    "900-1/4-400": 2,
    "900-1/4-500": 3,
    "900-2/4-300": 3,
    "900-2/4-400": 4,
    "900-2/4-500": 5,
    "900-3/4-300": 6,
    "900-3/4-400": 7,
    "900-3/4-500": 8,
    "900-4/4-300": 9,
    "900-4/4-400": 10,
    "900-4/4-500": 11,

    "400-0/4-300": 1,
    "400-0/4-400": 1,
    "400-0/4-500": 1,
    "400-1/4-300": 2,
    "400-1/4-400": 2,
    "400-1/4-500": 2,
    "400-2/4-300": 3,
    "400-2/4-400": 4,
    "400-2/4-500": 4,
    "400-3/4-300": 5,
    "400-3/4-400": 5,
    "400-3/4-500": 6,
    "400-4/4-300": 7,
    "400-4/4-400": 8,
    "400-4/4-500": 9,

}

def gun_position_calculation(distance, ratio):

    p1 = (-8,5, 0)
    p2 = (11.7, 0)
    r = distance/100
    angle = 0
    if ratio == "4/4":
        angle = 90
    if ratio == "3/4":
        angle = 90*3/4
    if ratio == "2/4":
        angle = 90/2
    if ratio == "1/4":
        angle = 90/4

    x = r*np.cos(np.radians(angle))
    y = r*np.sin(np.radians(angle))

    l1 = np.sqrt((p2[0]-x)**2 + (p2[1]-y)**2)
    l2 = np.sqrt((p1[0]-x)**2 + (p1[1]-y)**2)

    if y < 4:
        y = 4
    if y > 11:
        y = 11
    return  l1, l2, x, y
