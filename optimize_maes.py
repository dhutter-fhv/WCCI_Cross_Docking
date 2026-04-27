from maes import MAES
import copy
import numpy as np
def bch(x, lb, ub):
    """result = []
    for i in range(len(x)):
        result.append(max(lb[i], min(ub[i], x[i])))
    return np.array(result)"""
    return np.clip(x, lb, ub)
def rank(a, b, eps):
    r = list(range(len(a)))
    r.sort(key=lambda x: a[x])
    return r

def get_available(tunnel, t):
    available = []
    for i in range(len(tunnel)):
        if tunnel[i] != -1 and t[tunnel[i]] > 0:
            available.append(i)
    return available

def objective(s, p, box_inventory, n_bins, bin_size):
    indices = np.argsort(s)
    t = copy.deepcopy(box_inventory)
    tunnel = [-1] * 60
    bins = []
    box_changes = []
    index = 0
    p_index = 0
    for i in range(n_bins):
        current_bin = []
        arrivals = 0
        leavings = 0
        for j in range(bin_size):
            if sum(t) == 0:
                break
            while -1 in tunnel and index < len(indices):
                at = tunnel.index(-1)
                tunnel[at] = indices[index]
                index += 1
                arrivals += 1

            available = get_available(tunnel, t)
            p_window = 1.0 / len(available)
            if p[p_index] >= 1.0:
                #pick_at = len(available)-1
                pick_at = available[-1]
            #elif p[p_index] <= 0.0:
            elif p[p_index] < 0.0:
                #pick_at = 0
                pick_at = available[0]
            else:
                pick_at = available[int(p[p_index] / p_window)]
            #pick_at = available[int(p[p_index] / p_window)]
            if t[tunnel[pick_at]] > 0:
                if tunnel[pick_at] == -1:
                    print('???')
                current_bin.append(tunnel[pick_at])
                t[tunnel[pick_at]] -= 1
            if t[tunnel[pick_at]] <= 0:
                tunnel[pick_at] = -1
                leavings += 1
            p_index += 1
        bins.append(current_bin)
        box_changes.append((arrivals, leavings))
    return bins, box_changes

def evaluate(individual, n_boxes, t, n_bins, bin_size, colors, designs, A, L, C, D, wA, wL, wC, wD):
    bins, changes = objective(individual[:n_boxes], individual[n_boxes:], t, n_bins, bin_size)
    c_sum = 0
    d_sum = 0
    a_sum = 0
    l_sum = 0
    for j in range(len(bins)):
        c = [0] * len(colors)
        d = [0] * len(designs)
        for tablar in bins[j]:
            tablar_c = 0
            for i in range(len(colors)):
                color = colors[i]
                if tablar in color:
                    tablar_c = i
                    break
            c[tablar_c] += 1
            for i in range(len(designs)):
                design_c = 0
                design = designs[i]
                if tablar in design:
                    design_c = i
                    break
            d[design_c] += 1
        a_sum += abs(changes[j][0] - A)
        l_sum += abs(changes[j][1] -L)
        c_sum += abs(sum([c[k] - C[k] for k in range(len(c))]))
        d_sum += abs(sum([d[k] - D[k] for k in range(len(d))]))
    return ((a_sum * wA) + (l_sum * wL) + (c_sum * wC) + (d_sum * wD)), 0.0, 0.0

def calc_ideals(n_bins, n_boxes, colors, designs, box_inventory):
    T = (n_boxes)/(n_bins)
    C = []
    for color in colors:
        overall_inventory = 0
        for box in color:
            overall_inventory += box_inventory[box]
        C.append(overall_inventory/n_bins)
    D = []
    for design in designs:
        overall_inventory = 0
        for box in design:
            overall_inventory += box_inventory[box]
        D.append(overall_inventory/n_bins)
    return T, C, D

def run_alt(filename, bales, picking_order, material_attributes, boxes, bale_size, color_ids, design_ids, box_ids):

    Nt = len(bales)
    m = bale_size
    len_in = len(picking_order)
    bin_size = m
    n_bins = Nt



    colors = []
    designs = []
    for _ in range(len(color_ids)):
        colors.append([])
    for _ in range(len(design_ids)):
        designs.append([])
    for i in range(len(boxes)):
        colors[material_attributes[boxes[i][1]][0]].append(i)
        designs[material_attributes[boxes[i][1]][1]].append(i)

    box_inventory = [box[0] for box in boxes]

    T,C,D = calc_ideals(n_bins, len(boxes), colors, designs, box_inventory)
    A = T
    L = A
    wA, wC, wD = 1, 100, 10
    wL = wA
    mu = 10
    lamb = 40
    n_picks = bin_size * n_bins
    yInit = np.random.uniform(size=(1, len(boxes)+n_picks))
    time_limit = 600#10
    result = MAES(yInit, mu, lamb, 0.1, 0, time_limit, evaluate, [0.0] * len(yInit), [1.0] * len(yInit), bch, None, rank, len(boxes), box_inventory, n_bins, bin_size, colors, designs, A, L, C, D, wA, wL, wC, wD)
    #result = MAES(yInit, mu, lamb, 0.1, 0, n_evals, evaluate_cp if cp else evaluate_ga, [0.0] * len(data['s']), [1.0] * len(data['s']), bch, None, rank)
    # get result and fitness
    return result[0], result[1], result[4]

def run(filename):
        #Read Data

    n = 60 #Anzahl Bereitstellungsplätze
    m = 24 #Anzahl Produkte in Ballen

    f = open(filename)

    lines = f.readlines()
    sl = lines[1].split()
    nb_b = int(sl[0])
    nb_m = int(sl[1])
    nb_d = int(sl[2])
    nb_f = int(sl[3])
    Nt = int(sl[4])
    m = int(sl[5])
    bin_size = m
    n_bins = Nt

    len_in = len(lines)-2
    materials = [0 for k in range(len_in)]
    boxes = [0 for k in range(len_in)]
    design = [0 for k in range(len_in)]
    farben = [0 for k in range(len_in)]
    for k in range(len_in):
        line = lines[k + 2].split()
        boxes[k] =  int(line[0])
        materials[k] = int(line[1])
        design[k] =  line[2]
        farben[k] =  int(line[3])
    materialID = list(set(materials))   
    nb_materials = len(materialID)
    tablarID = list (set(boxes))
    nb_boxes = len(tablarID)
    designID = list (set(design))
    nb_designs = len(designID)
    farbeID = list (set(farben))
    nb_farben = len(farbeID)

    color_ids = list(range(len(farbeID)))
    design_ids = list(range(len(designID)))
    colors = []
    designs = []
    box_inventory = [boxes.count(t_id) for t_id in tablarID]
    for _ in range(len(farbeID)):
        colors.append([])
    for _ in range(len(designID)):
        designs.append([])
    for i in range(len(boxes)):
        if tablarID.index(boxes[i]) not in colors[farbeID.index(farben[i])]:
            colors[farbeID.index(farben[i])].append(tablarID.index(boxes[i]))
        if tablarID.index(boxes[i]) not in designs[designID.index(design[i])]:
            designs[designID.index(design[i])].append(tablarID.index(boxes[i]))
    T,C,D = calc_ideals(n_bins, nb_boxes, colors, designs, box_inventory)
    A = T
    L = A
    wA, wC, wD = 1, 100, 10
    wL = wA
    mu = 10
    lamb = 40
    n_picks = bin_size * n_bins
    yInit = np.random.uniform(size=(1, nb_boxes+n_picks))
    time_limit = 60
    result = MAES(yInit, mu, lamb, 0.1, 0, time_limit, evaluate, [0.0] * len(yInit), [1.0] * len(yInit), bch, None, rank, nb_boxes, box_inventory, n_bins, bin_size, colors, designs, A, L, C, D, wA, wL, wC, wD)
    #result = MAES(yInit, mu, lamb, 0.1, 0, n_evals, evaluate_cp if cp else evaluate_ga, [0.0] * len(data['s']), [1.0] * len(data['s']), bch, None, rank)
    # get result and fitness
    return result[0], result[1], result[4]

if __name__ == '__main__':
    import sys
    filename = sys.argv[1]
    output_file = sys.argv[2]
    best, fitness, history = run(filename)
    with open(output_file, 'a') as f:
        f.write(f'{filename};{fitness};0;{best};{history}\n')