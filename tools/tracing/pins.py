# Pin geometry (board.png coordinates) for the STM32F103C8T6 (LQFP48) and PE43703 (QFN32).
# Each pin: (name, toe_xy, outward_unit_vector)
STM = {1:"VBAT",2:"PC13",3:"PC14",4:"PC15",5:"OSC_IN",6:"OSC_OUT",7:"NRST",8:"VSSA",9:"VDDA",10:"PA0",11:"PA1",12:"PA2",
       13:"PA3",14:"PA4",15:"PA5",16:"PA6",17:"PA7",18:"PB0",19:"PB1",20:"PB2",21:"PB10",22:"PB11",23:"VSS_1",24:"VDD_1",
       25:"PB12",26:"PB13",27:"PB14",28:"PB15",29:"PA8",30:"PA9",31:"PA10",32:"PA11",33:"PA12",34:"PA13",35:"VSS_2",36:"VDD_2",
       37:"PA14",38:"PA15",39:"PB3",40:"PB4",41:"PB5",42:"PB6",43:"PB7",44:"BOOT0",45:"PB8",46:"PB9",47:"VSS_3",48:"VDD_3"}
PE = {1:"GND",2:"VDD",3:"P/S",4:"A0",5:"GND",6:"GND",7:"RF1",8:"GND",**{k:"GND" for k in range(9,17)},17:"GND",18:"RF2",19:"GND",
      20:"VSS_EXT",21:"A2",22:"A1",23:"LE",24:"CLK",25:"SI",26:"C16",27:"C8",28:"C4",29:"C2",30:"C1",31:"C0.5",32:"C0.25"}
def stm_pins():
    P = {}
    for k in range(12):
        y = 421 + 27.1 * k; P[1 + k] = ((702 - 0.023 * (y - 421), y), (-1, 0))          # left, top->bottom
        x = 803 + 28.1 * k; P[13 + k] = ((x, 826 + 0.026 * (x - 803)), (0, 1))           # bottom, left->right
        y = 733 - 27.1 * k; P[25 + k] = ((1226 + 0.023 * (y - 733), y), (1, 0))          # right, bottom->top
        x = 1124 - 27.9 * k; P[37 + k] = ((x, 317 - 0.026 * (1124 - x)), (0, -1))        # top, right->left
    return {n: (f"{n}:{STM[n]}",) + v for n, v in P.items()}
def pe_pins():
    P = {}
    L = [1168, 1196, 1223, 1251, 1277, 1304, 1331, 1358]; R = [1366, 1340, 1313, 1286, 1259, 1231, 1204, 1176]
    T = [1182, 1154, 1125, 1098, 1069, 1042, 1014, 989]
    for k in range(8):
        P[1 + k] = ((925, L[k]), (-1, 0)); P[17 + k] = ((1232, R[k]), (1, 0)); P[25 + k] = ((T[k], 1115), (0, -1))
        P[9 + k] = ((1000 + 24 * k, 1410), (0, 1))
    return {n: (f"{n}:{PE[n]}",) + v for n, v in P.items()}
