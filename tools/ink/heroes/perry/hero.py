"""Perry Thornberg: top hat, snakes, a trident with a lantern, and a drum that floats beside him. See ../HOWTO.md."""
import math

from puppet import *

PREFIX, SOURCE = "perry_", "perry"


def rule(x0, y0, zoom, *pts):
    """Places read off an enlarged picture."""
    return [(x0 + x / zoom, y0 + y / zoom) for x, y in pts]


STAFF = ["tip-butt"]
IDLE = Drawing(
    "idle", "perry/tier1_idle.png", foot=(320, 1016),
    joints=dict(
        hips=(335, 440), chest=(304, 259), neck=(300, 198), head=(273, 27),
        sh_l=(200, 262), el_l=(171, 369), ha_l=(184, 543), sh_r=(380, 266), el_r=(437, 393), ha_r=(508, 328),
        hip_l=(273, 478), kn_l=(212, 683), an_l=(198, 867), to_l=(198, 1003), hip_r=(369, 478), kn_r=(372, 669), an_r=(379, 846), to_r=(450, 956),
        tip=(539, 14), butt=(453, 778), drum=(102, 321),
        tl0=(225, 437), tl1=(157, 580), tl2=(116, 737), tr0=(410, 437), tr1=(444, 580), tr2=(488, 724),
        sk0=(196, 232), sk1=(180, 203), sk2=(228, 184),
    ),
    parent=dict(tip="ha_r", butt="ha_r", tl0="hips", tl1="tl0", tl2="tl1", tr0="hips", tr1="tr0", tr2="tr1", sk0="chest", sk1="sk0", sk2="sk1"),
    layers=[
        Layer("staff", bones=STAFF, area=[[
            (445, 5), (605, 5), (605, 215), (540, 215), (536, 300), (534, 345), (513, 380), (508, 440), (508, 478), (497, 480), (492, 505), (479.5, 600), (468, 700), (471, 742),
            (474, 765), (474, 800), (430, 800), (434, 742), (443, 735), (448.5, 700), (459, 600), (473, 500), (471, 480), (471, 440), (484, 436), (487, 395), (487.5, 370), (481, 358),
            (478.5, 336), (480, 300), (492, 288), (500, 215), (445, 215)]]),
        Layer("drum", bones=["drum"], area=[rule(0, 0, 1.465, (90, 445), (95, 425), (165, 402), (183, 415), (180, 447), (200, 450), (218, 480), (215, 498), (198, 500), (195, 480), (175, 465),
                                                 (185, 500), (205, 505), (203, 525), (140, 550), (122, 535), (120, 500), (100, 505), (105, 525), (90, 532), (80, 520), (85, 500), (118, 480), (112, 465))]),
        Layer("head", bones=["neck-head"], area=[[(205, 53), (215, 40), (240, 18), (262, 6), (300, 0), (322, 2), (333, 40), (345, 41), (353, 55), (348, 63), (343, 65), (351, 72), (353, 78), (372, 73), (384, 82),
              (379, 98), (373, 103), (377, 118), (382, 138), (377, 153), (367, 167), (360, 159), (354, 168), (350, 179), (342, 173), (338, 179), (331, 189), (323, 198.5), (312, 195), (300, 188.5),
              (290, 178.5), (284, 166), (277, 166), (274, 176), (268, 180), (264, 192), (256, 193), (253, 184), (246, 183), (243, 171), (237, 173), (239, 162), (232, 160), (224, 154), (231, 147),
              (212, 142), (205, 128), (213, 114), (224, 105), (219, 100), (221, 90), (226, 84), (218, 68)]]),
        Layer("snake", bones=["sk0-sk1", "sk1-sk2"], area=[[(167, 212), (165, 192), (175, 176), (195, 163), (212, 164), (228, 167), (238, 180), (246, 188), (247, 200), (238, 202), (228, 198), (212, 199),
              (204, 204), (204, 214), (209, 223), (210, 233), (196, 234), (180, 228)]]),
        Layer("arm_l", bones=ARM_L, area=[[(188, 242), (194, 239), (206, 239.5), (221, 246), (233, 257), (242, 271), (247.5, 288), (245, 303), (239, 318), (237, 332), (230, 352), (223, 363), (223, 381),
              (216, 389), (218, 400), (212, 420), (208, 440), (211, 450), (205, 466), (202, 490), (197, 503), (196, 517), (206, 525), (212.5, 534), (214, 553), (207, 561), (208, 572), (194, 582),
              (168, 575), (156, 562), (152, 567), (138, 568), (134, 552), (141, 545), (140, 510), (146, 503), (135, 496), (137, 480), (141, 465), (140, 428), (150, 423), (153, 400), (155, 380),
              (158, 376), (157, 359), (169, 349), (172, 330), (173, 312), (176, 300), (174, 290), (180, 277), (181.5, 256)]]),
        Layer("body", bones=BODY + ["hips-tl0", "tl0-tl1", "tl1-tl2", "hips-tr0", "tr0-tr1", "tr1-tr2"]),
        Layer("arm_r", bones=ARM_R, area=[[(403.5, 294), (412, 312), (417, 327), (425, 333), (426, 341), (435, 335), (446, 341), (460, 338), (472, 329), (485, 329), (490, 338), (488, 358), (494, 372),
              (491, 393), (466, 405), (440, 412), (414, 411), (409.5, 394), (402, 370), (397.5, 345), (398.5, 320)]], under=[[(404, 292), (382, 268), (374, 300), (382, 350), (409, 392), (402, 330)]]),
        Layer("glow", bones=["drum"], area=[[(20, 210), (140, 210), (151, 247), (147.5, 262), (146.5, 290), (151, 308), (161, 320), (170, 322), (171, 341), (158, 356), (156, 378), (151, 402), (140, 427), (20, 427)]]),
    ])

CAST = Drawing(
    "cast", "perry/tier1_cast.png", foot=(335, 1002), size=1.1,
    joints=dict(
        hips=(338, 556), chest=(278, 420), neck=(294, 362), head=(304, 198),
        sh_l=(250, 385), el_l=(212, 345), ha_l=(190, 258), sh_r=(403, 396), el_r=(455, 396), ha_r=(530, 390), fi_r=(587, 334),
        hip_l=(287, 607), kn_l=(150, 725), an_l=(88, 815), to_l=(55, 885), hip_r=(382, 600), kn_r=(498, 690), an_r=(553, 874), to_r=(640, 985),
        tip=(507, 13), butt=(33, 428), drum=(588, 256),
        tl0=(174, 495), tl1=(89, 471), tl2=(17, 539), tm0=(164, 546), tm1=(89, 628), tm2=(72, 744), tb0=(294, 696), tb1=(259, 792), tr0=(403, 519), tr1=(457, 567), tr2=(481, 607),
        sn0=(396, 341), sn1=(444, 304), sn2=(478, 334),
    ),
    parent=dict(tip="ha_l", butt="ha_l", fi_r="ha_r", tl0="hips", tl1="tl0", tl2="tl1", tm0="hips", tm1="tm0", tm2="tm1", tb0="hips", tb1="tb0", tr0="hips", tr1="tr0", tr2="tr1",
                sn0="chest", sn1="sn0", sn2="sn1"),
    layers=[
        Layer("hand", bones=["el_r-ha_r", "ha_r-fi_r"], area=[rule(440, 240, 4.583, (335, 600), (370, 560), (378, 520), (370, 400), (365, 345), (385, 325), (420, 345), (435, 420), (445, 520), (470, 515),
              (520, 430), (575, 310), (600, 302), (622, 320), (615, 360), (560, 470), (535, 545), (560, 550), (650, 500), (740, 455), (772, 465), (772, 490), (700, 535), (620, 570), (585, 600),
              (585, 625), (650, 645), (780, 655), (788, 680), (750, 705), (640, 690), (560, 690), (500, 740), (440, 760), (380, 765), (392, 800), (385, 860), (370, 880), (395, 950), (370, 985),
              (335, 960), (320, 1030), (280, 1035), (270, 1000), (300, 900), (255, 860), (200, 780), (190, 690), (230, 620), (290, 590))]),
        Layer("drum", bones=["drum"], area=[rule(0, 0, 1.465, (780, 330), (795, 310), (865, 283), (880, 292), (885, 345), (930, 350), (948, 365), (945, 385), (925, 380), (905, 360), (888, 362),
              (935, 400), (937, 420), (860, 462), (842, 455), (838, 400), (820, 410), (806, 430), (808, 450), (790, 456), (782, 440), (795, 415), (825, 392), (830, 380), (788, 350))]),
        Layer("head", bones=["neck-head"], area=[[(243, 224), (250, 214.5), (262, 203), (275, 193.5), (290, 186), (300, 181.5), (320, 176), (347, 177), (361, 187), (364, 216), (371, 216), (382, 230), (381, 241), (377, 246), (388, 243), (404, 253),
              (403, 273), (395, 283), (398, 293), (401, 310), (396, 324), (382, 341), (375, 330), (368, 328), (363, 339), (357, 332), (351, 340), (345, 349), (338, 358.5), (330, 358), (320, 353.5),
              (311, 345), (306, 334), (301, 328), (297, 334), (293, 343), (286, 342), (283, 334), (278, 331), (268, 338), (271, 326), (267, 319), (257, 316), (262, 307), (254, 301), (241, 303),
              (232, 291), (246, 272), (253, 267), (250, 261), (252, 252), (250, 237)]]),
        Layer("snake", bones=["sn0-sn1", "sn1-sn2"], area=[[(364, 343), (386, 337), (399, 320), (414, 302), (440, 292), (470, 294), (484, 308), (480, 325), (492, 334), (492, 354), (480, 354), (468, 346), (450, 346),
              (435, 339), (426, 351), (412, 364), (401, 364), (394, 353), (380, 346)]]),
        Layer("body", bones=BODY + ["hips-tl0", "tl0-tl1", "tl1-tl2", "hips-tm0", "tm0-tm1", "tm1-tm2", "hips-tb0", "tb0-tb1", "hips-tr0", "tr0-tr1", "tr1-tr2"]),
        Layer("staff", bones=STAFF, area=[[(5, 395), (5, 455), (60, 455), (95, 400), (140, 330), (164.5, 300), (170.5, 289.5), (177, 285), (182, 281.5), (191, 278.7), (201.8, 271.4), (206, 270),
              (216.8, 259), (218.5, 249.5), (217, 246.8), (219.5, 245.4), (240, 227), (249.8, 218), (259, 209.5), (278, 192.3), (300, 181), (345, 178), (430, 178), (520, 90), (520, 0), (300, 0), (150, 200)]]),
        Layer("sleeve", bones=ARM_L, area=[rule(150, 180, 3.667, (55, 435), (75, 400), (110, 385), (150, 365), (190, 335), (212, 328), (245, 395), (300, 455), (322, 468), (285, 492), (245, 525),
              (220, 585), (222, 640), (255, 688), (200, 660), (140, 610), (60, 530))], under=[rule(150, 180, 3.667, (290, 470), (420, 480), (420, 720), (255, 690), (225, 640), (222, 585), (247, 527))]),
        Layer("glow", bones=["drum"], area=[rule(0, 0, 1.465, (715, 205), (900, 200), (1005, 290), (1005, 520), (940, 590), (900, 625), (790, 625), (765, 600), (740, 540), (712, 520), (716, 440), (690, 420), (690, 300))]),
    ])
HURT = Drawing(
    "hurt", "perry/tier1_hurt.png", foot=(300, 977), size=0.94,
    joints=dict(
        hips=(332, 440), chest=(285, 290), neck=(222, 218), head=(150, 25),
        sh_l=(155, 280), el_l=(140, 360), ha_l=(282, 305), sh_r=(345, 290), el_r=(402, 380), ha_r=(467, 465),
        hip_l=(290, 500), kn_l=(290, 680), an_l=(150, 840), to_l=(115, 965), hip_r=(380, 500), kn_r=(455, 640), an_r=(392, 850), to_r=(450, 925),
        tip=(640, 815), butt=(440, 430), drum=(370, 205),
        tl0=(230, 470), tl1=(150, 590), tl2=(85, 730), tb0=(370, 600), tb1=(335, 700), sk0=(115, 260), sk1=(90, 235), sk2=(125, 205),
    ),
    parent=dict(tip="ha_r", butt="ha_r", tl0="hips", tl1="tl0", tl2="tl1", tb0="hips", tb1="tb0", sk0="chest", sk1="sk0", sk2="sk1"),
    layers=[
        Layer("staff", bones=STAFF, area=[[(445, 443), (451, 438), (460, 433.5), (469, 435), (475, 440), (485, 440), (505, 470), (508, 505), (530, 550), (560, 610), (610, 630), (660, 680),
              (688, 760), (688, 840), (620, 840), (540, 800), (500, 730), (496, 690), (505, 640), (515, 625), (495, 570), (462, 515), (448, 510), (430, 490), (428, 470), (440, 463.5),
              (449, 466), (450.5, 455)]]),
        Layer("drum", bones=["drum"], area=[[(322, 180), (345, 165), (372, 152), (394, 162), (402, 176), (430, 180), (446, 198), (440, 215), (424, 214), (424, 235), (400, 257), (375, 270), (348, 266),
              (346, 235), (324, 205)]]),
        Layer("head", bones=["neck-head"], area=[[(79, 97), (92, 75), (120, 43), (155, 20), (185, 19), (198, 32), (207, 53), (226, 51), (238, 61), (235, 73), (227, 77), (230, 81), (245, 73),
              (264, 77), (273, 95), (274, 107), (288, 118), (302, 145), (302, 164), (289, 164), (275, 151), (276, 158), (271, 163), (271, 180), (263, 182), (257, 191), (250.5, 188), (250, 198),
              (247.5, 206), (247, 217), (240, 221.5), (224, 219), (208, 214), (198, 207.5), (192, 203), (184, 203), (180, 206), (179, 217), (172, 223), (168, 216), (161, 222), (157, 211), (149, 212),
              (149, 204), (143, 196.5), (131, 194.5), (128, 188), (133, 183), (118, 185), (104, 173), (106, 159), (119, 147), (110, 140), (110, 129), (114, 124), (100, 111), (81, 105)]]),
        Layer("snake", bones=["sk0-sk1", "sk1-sk2"], area=[[(72, 240), (75, 215), (90, 197), (115, 191), (130, 195), (143, 199), (148, 215), (144, 232), (138, 241), (127, 239), (117, 236), (112.5, 238),
              (115, 246), (128, 248), (123, 258), (121.5, 270), (100, 272), (80, 261)]]),
        Layer("body", bones=BODY + ["hips-tl0", "tl0-tl1", "tl1-tl2", "hips-tb0", "tb0-tb1"]),
    ])

JOY = Drawing(
    "joy", "perry/tier1_victory.png", foot=(320, 1000), size=1.21,
    joints=dict(
        hips=(352, 530), chest=(322, 400), neck=(294, 346), head=(245, 190),
        sh_l=(235, 410), el_l=(178, 495), ha_l=(150, 385), sh_r=(390, 380), el_r=(440, 350), ha_r=(517, 262),
        hip_l=(310, 600), kn_l=(240, 755), an_l=(188, 895), to_l=(180, 995), hip_r=(400, 600), kn_r=(418, 780), an_r=(428, 890), to_r=(490, 975),
        tip=(577, 12), butt=(458, 535), drum=(140, 297),
        tl0=(255, 560), tl1=(170, 660), tl2=(130, 770), tr0=(420, 560), tr1=(470, 660), tr2=(505, 740), sk0=(218, 375), sk1=(193, 345), sk2=(222, 332),
    ),
    parent=dict(tip="ha_r", butt="ha_r", tl0="hips", tl1="tl0", tl2="tl1", tr0="hips", tr1="tr0", tr2="tr1", sk0="chest", sk1="sk0", sk2="sk1"),
    layers=[
        Layer("staff", bones=STAFF, area=[[(465, 0), (625, 0), (625, 215), (560, 215), (546, 235), (546, 285), (532, 290), (524, 330), (512, 385), (510, 420), (487, 505), (480, 520), (482, 552),
              (440, 552), (440, 505), (453, 498), (470, 410), (472, 380), (483, 375), (490.5, 350), (502.5, 300), (501, 297), (496, 292), (491.5, 283), (491, 277), (493.5, 265), (494, 250),
              (500, 240), (512, 236), (508, 215), (465, 205)]]),
        Layer("drum", bones=["drum"], area=[[(100, 278), (125, 262), (148, 253), (156, 268), (153, 283), (175, 283), (187, 297), (185, 309), (172, 309), (160, 298), (156, 301), (166, 312), (179, 320),
              (170, 334), (140, 342), (129, 335), (130, 318), (122, 318), (118, 331), (106, 337), (98, 328), (104, 315), (122, 303), (130, 300), (125, 291), (105, 292)]]),
        Layer("head", bones=["neck-head"], area=[[(195, 246), (204, 224), (224, 202), (254, 189), (284, 186), (293, 198), (298, 208), (311, 209), (316, 218), (309, 226), (316, 232), (318, 237), (328, 232),
              (341, 236), (344, 248), (354, 257), (362, 278), (354, 302), (342, 301), (339, 317), (331, 319), (329, 325), (327, 337), (322, 341), (314, 339.5), (304, 335), (292, 327), (283, 320),
              (277, 321), (278, 335), (276, 346), (270, 344), (264, 338), (262, 345), (253, 339), (247, 336), (244, 329), (238, 322), (228, 320), (212, 319), (205, 306), (207, 296), (213, 284), (223, 279),
              (220, 272), (225, 266), (214, 256), (197, 250)]]),
        Layer("snake", bones=["sk0-sk1", "sk1-sk2"], area=[[(181, 352), (183, 334), (195, 323), (216, 319), (230, 323), (234, 337), (246, 338), (246, 353), (234, 354), (226, 359), (213, 357), (208.5, 353),
              (209, 362), (217, 367), (228, 370), (234, 373), (232, 384), (212, 385), (195, 379), (184, 366)]]),
        Layer("body", bones=BODY + ["hips-tl0", "tl0-tl1", "tl1-tl2", "hips-tr0", "tr0-tr1", "tr1-tr2"]),
        Layer("glow", bones=["drum"], area=[[(62, 212), (190, 212), (208, 280), (204, 312), (185, 330), (181, 350), (183, 366), (171, 369), (160, 362.5), (150, 361), (138, 362.5), (128, 366), (122, 378), (62, 378)]]),
    ])
DRAWINGS = {"idle": IDLE, "cast": CAST, "hurt": HURT, "joy": JOY}
CLOTH = {"idle": [["tl0", "tl1", "tl2"], ["tr0", "tr1", "tr2"]],
         "cast": [["tl0", "tl1", "tl2"], ["tm0", "tm1", "tm2"], ["tb0", "tb1"], ["tr0", "tr1", "tr2"]]}


def swinging(poses, seconds, loop=False):
    """The coat hangs loose; the snake holds its head up by itself."""
    return trail(trail(poses, CLOTH["cast"], stiff=90, damp=8, seconds=seconds, loop=loop), [["sn0", "sn1", "sn2"]], stiff=420, damp=26, seconds=seconds, loop=loop, share=0.4)


def standing(t):
    """Idle at t, 0 to 1: one slow breath. The legs keep perfectly still; chest, shoulders and head rise, the snake looks around, and the drum floats."""
    p = IDLE.pose()
    breath, late = wave(t, 1), wave(t, 1, 0.08)
    p.shift("chest", 0.0, -1.7 * breath)
    for s in ("sh_l", "sh_r"):
        p.shift(s, 0.0, -0.8 * late)
    p.turn("head", 0.9 * wave(t, 1, 0.2)).turn("ha_l", 0.9 * late, about="sh_l")
    p.turn("sk1", 3.0 * wave(t, 1, 0.35)).turn("sk2", 4.0 * wave(t, 1, 0.45))
    # The coat stirs in a draught of its own.
    p.turn("tl1", 1.0 * wave(t, 1, 0.3)).turn("tl2", 1.8 * wave(t, 1, 0.45)).turn("tr2", 1.2 * wave(t, 1, 0.55))
    p.shift("drum", 1.5 * wave(t, 1, 0.3), -5.0 * wave(t, 1)).fade("glow", 0.86 + 0.14 * wave(t, 1, 0.1))
    return p


def idle():
    return [standing(i / 20) for i in range(20)]


def striking(i):
    """Frame i of the strike: he draws back, whips the trident over his head until it points at the foe, holds it there, and comes back to guard."""
    p = CAST.pose()
    p.shift("hips", track(i, (0, 0), (2.6, -9), (4.2, 13, gather), (8, 10), (15, 0)), track(i, (0, 0), (2.6, 5), (4.2, 4, gather), (8, 3), (15, 0)))
    p.turn("chest", track(i, (0, 0), (2.6, -8), (4.2, 9, gather), (5.2, 7), (8, 6), (15, 0)))
    p.turn("head", track(i, (0, 0), (2.6, 5), (4.2, -6, gather), (8, -4), (15, 0)))
    x, y = p.at["ha_l"]
    p.reach("ha_l", x + track(i, (0, 0), (2.6, -6), (4.2, 26, gather), (8, 23), (14, 0)), y + track(i, (0, 0), (2.6, 3), (4.2, -6, gather), (8, -5), (14, 0)), follow=0.0)
    lean = track(i, (0, 0), (2.6, -24), (4.2, 53, gather), (5.2, 45), (8, 43), (14.5, 0))
    for j in ("tip", "butt"):
        p.turn(j, lean, about="ha_l")
    x, y = p.at["ha_r"]
    p.reach("ha_r", x + track(i, (0, 0), (2.6, -14), (4.2, 7, gather), (8, 5), (15, 0)), y + track(i, (0, 0), (2.6, 6), (4.2, -2, gather), (15, 0)), follow=0.4)
    # The blow throws the drum up; it is back above his hand when the staff has left the place.
    p.shift("drum", track(i, (0, 0), (2.6, -10), (5, 6, quick), (9, 4), (15, 0)), track(i, (0, 0), (2.4, 9), (5, -50, quick), (8, -54), (14, 0)))
    p.fade("glow", track(i, (0, 0.55), (2.6, 0.75), (4.2, 1.0), (8, 1.0), (15, 0.55)))
    return p


def combat():
    return swinging([striking(i) for i in range(16)], 0.048, loop=True)


def lean(p):
    """Which way the staff points, in degrees: 0 is to the right, 90 straight up."""
    (x0, y0), (x1, y1) = p.at["butt"], p.at["tip"]
    return math.degrees(math.atan2(y0 - y1, x1 - x0))


def grip(p, hand, x, y, angle):
    """The hand with the staff goes to a place, and the staff points where it is told."""
    p.reach(hand, x, y, follow=0.0)
    by = lean(p) - angle
    for j in ("tip", "butt"):
        p.turn(j, by, about=hand)
    return p


def float_to(p, x, y, glow=None):
    p.at["drum"] = (x, y)
    return p if glow is None else p.fade("glow", glow)


def swish(p, hand, a, b, r=88, wide=9.0):
    """The trail of the lantern from one angle of the staff to another."""
    x, y = p.at[hand]
    return Smear(arc(x, y, r, -a, -b, wide), color=(190, 235, 160), strong=0.55)


def guard(i=0):
    """A frame of the strike as it is really drawn, with the coat in its swing, so that the clips before and after it join without a jump."""
    return combat()[i]


def place(p, joint):
    return p.at[joint]


def entering():
    """He dips, swings the trident once round over his head from the right hand into the left, and lands in guard."""
    start, end = standing(0), guard()
    a0, a1 = lean(start), lean(end) + 360
    angle = lambda i: track(i, (0, a0), (1.3, a0 - 9), (7, a1 + 9, lambda u: u ** 1.25), (11, a1))  # noqa: E731
    (hx, hy), (gx, gy) = place(start, "ha_r"), place(end, "ha_l")
    (dx, dy), (ex, ey) = place(start, "drum"), place(end, "drum")
    poses, extra = [], {}
    for i in range(12):
        u = track(i, (0, 0), (1.2, 0.04), (6.5, 1.03), (9, 1))
        if i < 4:
            p, hand = between(start, end, 0.7 * u), "ha_r"
            # The free arm stays near the coat, which is not painted where the arm covers it.
            (sx, sy), (x, y) = place(start, "ha_l"), place(p, "ha_l")
            p.reach("ha_l", sx + 0.35 * (x - sx), sy + 0.35 * (y - sy))
            grip(p, hand, track(i, (0, hx), (1.2, hx + 2), (4, 8)), track(i, (0, hy), (1.2, hy + 6), (4, -268)), angle(i))
        else:
            p, hand = between(end, start, 0.7 * (1 - u)), "ha_l"
            grip(p, hand, track(i, (3, -6), (8, gx)), track(i, (3, -270), (8, gy)), angle(i))
            fx, fy = place(end, "ha_r")
            p.reach("ha_r", track(i, (3, 20), (6.5, fx + 6), (10, fx)), track(i, (3, -235), (6.5, fy - 3), (10, fy)), follow=1.0)
        p.shift("hips", 0, track(i, (0, 0), (1.3, 7), (3.5, -5), (6.5, 7), (11, 0)))
        v = track(i, (0, 0), (1, 0), (8.5, 1))
        float_to(p, dx + (ex - dx) * v, dy + (ey - dy) * v - 78 * math.sin(math.pi * v), track(i, (0, 0.86), (5, 1), (11, 0.55)))
        poses.append(p)
        if 2 <= i <= 7:
            extra[i] = swish(p, hand, angle(i - 1.3), angle(i))
    poses[0], poses[11] = start, end
    swinging(poses[1:11], 0.03)
    return [Frame(extra[i], p) if i in extra else p for i, p in enumerate(poses)]


def beaten(i):
    """Struck: 0 is the guard, 2 the blow, 5 to 9 he sinks together, then he shakes it off and stands up again."""
    p = HURT.pose()
    p.shift("hips", track(i, (1, -4), (2.3, -15, quick), (5, -9), (9, -5), (15, 0)), track(i, (1, -4), (2.3, -2), (5, 6), (9, 17), (10.5, 15), (15, -4)))
    p.turn("chest", track(i, (1, 0), (2.3, -9, quick), (5, 3), (9, 13), (10.5, 12), (15, 4)))
    p.turn("head", track(i, (1, 6), (2.3, -10, quick), (5, 4), (9, 15), (10.3, 14), (11.2, 6), (12, 13), (12.8, 5), (15, 2)))
    x, y = p.at["ha_l"]
    p.reach("ha_l", x + track(i, (1, 14), (2.3, 10), (5, 0), (9, -4)), y + track(i, (1, -14), (2.3, -12), (5, 0), (9, 10), (15, 6)), follow=0.6)
    return p


def failure():
    first, last = guard(), standing(0)
    a0, down, a1 = lean(first), lean(HURT.pose()), lean(last)
    (gx, gy), (hx, hy) = place(first, "ha_l"), place(last, "ha_r")
    (dx, dy), (ex, ey) = place(first, "drum"), place(last, "drum")
    angle = lambda i: track(i, (0, a0), (1, 18, gather), (2.4, down - 12, quick), (4, down + 4), (6, down), (9, down - 7), (11.5, down - 7), (13, down - 12), (16.4, a1 + 7), (19, a1))  # noqa: E731
    poses, extra = [], {}
    for i in range(20):
        hurt = beaten(i)
        if i < 2:
            p, hand = between(first, hurt, 0.28 * i), "ha_l"
            grip(p, hand, gx - 6 * i, gy - 4 * i, angle(i))
        elif i < 15:
            p, hand = between(hurt, last, track(i, (12, 0), (16.5, 0.75))), "ha_r"
            x, y = hurt.at["ha_r"]
            v = track(i, (12.5, 0), (17, 1))
            grip(p, hand, x + (hx - x) * v - 16 * math.sin(math.pi * v) + track(i, (2, 10), (5, 0)), y + (hy - y) * v + track(i, (2, -30), (4, 0)), angle(i))
        else:
            v = track(i, (12.5, 0), (17, 1))
            p, hand = between(last, hurt, track(i, (12, 1), (18, 0))), "ha_r"
            x, y = hurt.at["ha_r"]
            grip(p, hand, x + (hx - x) * v - 16 * math.sin(math.pi * v), y + (hy - y) * v, angle(i))
        # The blow throws the drum behind him; it falls, jumps once and lies there until he is on his feet.
        if i <= 5:
            u = i / 5
            float_to(p, dx + (-112 - dx) * u, dy + (-14 - dy) * u * u - 55 * math.sin(math.pi * u) * (1 - 0.4 * u))
        else:
            v = track(i, (12, 0), (17.5, 1))
            float_to(p, -112 + (ex + 112) * v, -14 - track(i, (5, 0), (6, 13, quick), (7, 0, gather), (8, 3, quick), (8.8, 0)) + (ey + 14) * v)
        glow = track(i, (0, 0.55), (1.6, 0), (15, 0), (19, last.solid["glow"]))
        if "glow" in {layer.name for layer in p.drawing.layers}:
            p.fade("glow", glow)
        poses.append(p)
        if i in (1, 2, 14, 15, 16):
            extra[i] = swish(p, hand, angle(i - 0.9), angle(i), wide=7.0)
    poses[0], poses[19] = first, last
    trail(poses[1:19], [["tl0", "tl1", "tl2"], ["tb0", "tb1"], ["tr0", "tr1", "tr2"]], stiff=70, damp=8, seconds=0.09)
    return [Frame(extra[i], p) if i in extra else p for i, p in enumerate(poses)]


def laughing(i):
    """Triumph: he lands from the jump at 7, throws staff and fist up at 9, and laughs."""
    p = JOY.pose()
    p.shift("hips", 0, track(i, (3, 0), (7, 9), (9, -2, over), (11.2, 1.2), (13.4, -0.6), (15, 0)))
    p.turn("chest", track(i, (3, 4), (7, 5), (9, -3, over), (15, 0)))
    p.turn("head", track(i, (3, 0), (7, 7), (9, -6, over), (11.2, -2), (13.4, -5), (16, 0)))
    x, y = p.at["ha_l"]
    p.reach("ha_l", x, y + track(i, (3, 0), (7, 24), (9, -10, over), (11.2, 4), (13.4, -4), (15.5, 0)), follow=0.7)
    p.turn("sk1", track(i, (7, 0), (9, -10), (11, 6), (13, -4), (15, 0)))
    return p


def celebrate():
    first, last = guard(15), standing(0)
    top = JOY.pose()
    a0, a1, a2 = lean(first), lean(top) + 360, lean(last) + 360
    angle = lambda i: track(i, (0, a0), (1.4, a0 - 14), (6.6, a1 + 8, lambda u: u ** 1.15), (9, a1), (11, a1 + 3), (13.5, a1), (17.5, a2 + 2), (19, a2))  # noqa: E731
    (gx, gy), (jx, jy), (hx, hy) = place(first, "ha_l"), place(top, "ha_r"), place(last, "ha_r")
    (dx, dy), (ex, ey), (fx, fy) = place(first, "drum"), place(top, "drum"), place(last, "drum")
    poses, extra = [], {}
    for i in range(20):
        joy = laughing(i)
        jump = 24 * math.sin(math.pi * min(max((i - 2.6) / 4.2, 0), 1))
        if i < 4:
            p, hand = between(first, joy, track(i, (0, 0), (1.4, 0.03), (5, 0.8))), "ha_l"
            grip(p, hand, track(i, (0, gx), (1.4, gx - 4), (4, -4)), track(i, (0, gy), (1.4, gy + 10), (4, -236)), angle(i))
            p.shift("hips", 0, track(i, (0, 0), (1.5, 13), (3, -2)))
        elif i < 16:
            p, hand = between(joy, last if i > 9 else first, track(i, (3, 0.45), (6, 0), (13, 0), (17, 0.7))), "ha_r"
            v = track(i, (13, 0), (17.5, 1))
            y = jy + track(i, (4, 34), (6.5, 24), (7.5, 30), (9, 9, over), (11.2, 15), (13.4, 11), (16, 8))
            grip(p, hand, track(i, (4, 14), (7, jx)) * (1 - v) + hx * v, y * (1 - v) + hy * v, angle(i))
        else:
            p, hand = between(last, joy, track(i, (13, 0.8), (18.5, 0))), "ha_r"
            v = track(i, (13, 0), (17.5, 1))
            grip(p, hand, jx * (1 - v) + hx * v, jy * (1 - v) + hy * v, angle(i))
        v, w = track(i, (0.5, 0), (6, 1)), track(i, (13, 0), (18, 1))
        ring = 2 * math.pi * track(i, (6, 0), (13.5, 2, lambda u: u))
        x, y = dx + (ex - dx) * v, dy + (ey - dy) * v - 70 * math.sin(math.pi * v)
        float_to(p, (x + 13 * math.sin(ring)) * (1 - w) + fx * w, (y - 9 + 9 * math.cos(ring) - 6 * math.sin(math.pi * v)) * (1 - w) + fy * w, track(i, (0, 0.55), (5, 1), (13, 1), (19, last.solid["glow"])))
        if jump > 0:
            for j, (x, y) in p.at.items():
                if j != "drum":
                    p.at[j] = (x, y - jump)
        poses.append(p)
        if 2 <= i <= 7:
            extra[i] = swish(p, hand, angle(i - 0.9), angle(i))
    poses[0], poses[19] = first, last
    trail(poses[1:19], [["tl0", "tl1", "tl2"], ["tr0", "tr1", "tr2"], ["tm0", "tm1", "tm2"], ["tb0", "tb1"]], stiff=60, damp=8, seconds=0.09)
    return [Frame(extra[i], p) if i in extra else p for i, p in enumerate(poses)]


CLIPS = {"idle": idle, "combat_enter": entering, "combat": combat, "failure": failure, "celebrate": celebrate}
# The second coat's painting still has clouds of its old background around the trident.
SINGLES = {"tier2_idle": {"clear": [[(465, 0), (523, 0), (514, 12), (498, 34), (468, 34)], [(566, 95), (622, 95), (622, 146), (598, 168), (562, 168), (568, 130)]]}}
