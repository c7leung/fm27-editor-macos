"""Football Manager player attribute labels, grouped as in the player profile."""

GROUPS = {
    "技术": {
        "corners": "角球", "crossing": "传中", "dribbling": "盘带", "finishing": "射门",
        "first_touch": "停球", "free_kicks": "任意球", "heading": "头球", "long_shots": "远射",
        "long_throws": "界外球", "marking": "盯人", "passing": "传球", "penalty_taking": "点球",
        "tackling": "抢断", "technique": "技术",
    },
    "精神": {
        "aggression": "侵略性", "anticipation": "预判", "bravery": "勇敢", "composure": "镇定",
        "concentration": "集中", "decisions": "决断", "determination": "决心", "flair": "想象力",
        "leadership": "领导力", "off_the_ball": "无球跑动", "positioning": "防守站位",
        "teamwork": "团队合作", "vision": "视野", "work_rate": "工作投入",
    },
    "身体": {
        "acceleration": "爆发力", "agility": "灵活", "balance": "平衡", "jumping_reach": "弹跳",
        "natural_fitness": "体质", "pace": "速度", "stamina": "耐力", "strength": "强壮",
        "left_foot": "左脚", "right_foot": "右脚",
    },
    "门将": {
        "aerial_reach": "制空能力", "command_of_area": "禁区指挥", "communication": "沟通",
        "eccentricity": "神经指数", "handling": "手控球", "kicking": "开球",
        "one_on_ones": "一对一", "punching": "击球倾向", "reflexes": "反应",
        "rushing_out": "出击倾向", "throwing": "手抛球",
    },
    "隐藏属性": {
        "consistency": "稳定性", "dirtiness": "肮脏", "important_matches": "大赛发挥",
        "injury_proneness": "受伤倾向", "versatility": "多面性",
    },
}

GROUP_NAMES_EN = {
    "技术": "Technical", "精神": "Mental", "身体": "Physical",
    "门将": "Goalkeeping", "隐藏属性": "Hidden Attributes",
}

LABELS_EN = {
    "corners": "Corners", "crossing": "Crossing", "dribbling": "Dribbling",
    "finishing": "Finishing", "first_touch": "First Touch", "free_kicks": "Free Kick Taking",
    "heading": "Heading", "long_shots": "Long Shots", "long_throws": "Long Throws",
    "marking": "Marking", "passing": "Passing", "penalty_taking": "Penalty Taking",
    "tackling": "Tackling", "technique": "Technique",
    "aggression": "Aggression", "anticipation": "Anticipation", "bravery": "Bravery",
    "composure": "Composure", "concentration": "Concentration", "decisions": "Decisions",
    "determination": "Determination", "flair": "Flair", "leadership": "Leadership",
    "off_the_ball": "Off the Ball", "positioning": "Positioning", "teamwork": "Teamwork",
    "vision": "Vision", "work_rate": "Work Rate",
    "acceleration": "Acceleration", "agility": "Agility", "balance": "Balance",
    "jumping_reach": "Jumping Reach", "natural_fitness": "Natural Fitness", "pace": "Pace",
    "stamina": "Stamina", "strength": "Strength", "left_foot": "Left Foot", "right_foot": "Right Foot",
    "aerial_reach": "Aerial Reach", "command_of_area": "Command of Area", "communication": "Communication",
    "eccentricity": "Eccentricity", "handling": "Handling", "kicking": "Kicking",
    "one_on_ones": "One on Ones", "punching": "Punching (Tendency)", "reflexes": "Reflexes",
    "rushing_out": "Rushing Out (Tendency)", "throwing": "Throwing",
    "consistency": "Consistency", "dirtiness": "Dirtiness", "important_matches": "Important Matches",
    "injury_proneness": "Injury Proneness", "versatility": "Versatility",
}
