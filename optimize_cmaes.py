
import random
import copy

from pymoo.core.problem import Problem
from pymoo.core.problem import ElementwiseProblem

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
                pick_at = len(available)-1
            elif p[p_index] <= 0.0:
                pick_at = 0
            else:
                pick_at = available[int(p[p_index] / p_window)]
            #pick_at = available[int(p[p_index] / p_window)]
            if t[tunnel[pick_at]] > 0:
                current_bin.append(tunnel[pick_at])
                t[tunnel[pick_at]] -= 1
            if t[tunnel[pick_at]] <= 0:
                tunnel[pick_at] = -1
                leavings += 1
            p_index += 1
        bins.append(current_bin)
        box_changes.append((arrivals, leavings))
    return bins, box_changes


class CDProblem(ElementwiseProblem):

    def __init__(self, n_bins, n_boxes, n_picks, bin_size, colors, designs, t, wA, wL, wC, wD, A, L, C, D):
        super().__init__(n_var=n_boxes+n_picks, n_obj=1, xl=0.0, xu=1.0)
        self.n_boxes = n_boxes
        self.t = t
        self.n_bins = n_bins
        self.bin_size = bin_size
        self.colors = colors
        self.designs = designs
        self.n_picks = n_picks
        self.wA = wA
        self.wL = wL
        self.wC = wC
        self.wD = wD
        self.A = A
        self.L = L
        self.C = C
        self.D = D

    def _evaluate(self, individual, out):
        bins, changes = objective(individual[:self.n_boxes], individual[self.n_boxes:], self.t, self.n_bins, self.bin_size)
        c_sum = 0
        d_sum = 0
        a_sum = 0
        l_sum = 0
        for j in range(len(bins)):
            c = [0] * len(self.colors)
            d = [0] * len(self.designs)
            for tablar in bins[j]:
                tablar_c = 0
                for i in range(len(self.colors)):
                    color = self.colors[i]
                    if tablar in color:
                        tablar_c = i
                        break
                c[tablar_c] += 1
                for i in range(len(self.designs)):
                    design_c = 0
                    design = self.designs[i]
                    if tablar in design:
                        design_c = i
                        break
                    d[design_c] += 1
            a_sum += abs(changes[j][0] - self.A)
            l_sum += abs(changes[j][1] -self.L)
            c_sum += abs(sum([c[k] - self.C[k] for k in range(len(c))]))
            d_sum += abs(sum([d[k] - self.D[k] for k in range(len(d))]))
        out['F'] = (a_sum * self.wA) + (l_sum * self.wL) + (c_sum * self.wC) + (d_sum * self.wD)

from pymoo.core.callback import Callback
class HistoryCallback(Callback):

    def __init__(self):
        super().__init__()
        self.fitness = []

    def notify(self, algorithm):
        f = algorithm.pop.get("F").min()
        if len(self.fitness) == 0:
            self.fitness.append(f)
        elif f < self.fitness[-1]:
            self.fitness.append(f)
        else:
            self.fitness.append(self.fitness[-1])


import numpy as np
from pymoo.optimize import minimize
from pymoo.termination import get_termination

from pymoo.algorithms.soo.nonconvex.cmaes import CMAES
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
    n_picks = bin_size * n_bins

    problem = CDProblem(n_bins, nb_boxes, n_picks, bin_size, colors, designs, box_inventory, wA, wL, wC, wD, A, L, C, D)
    algorithm = CMAES(x0=np.random.random(problem.n_var))
    termination = get_termination('time', '00:10:00') #TIME LIMIT
    callback = HistoryCallback()
    result = minimize(problem, algorithm, termination=termination, verbose=False, callback=callback)
    result_vector = result.X
    fitness = result.F
    return result_vector, fitness, callback.fitness

if __name__ == '__main__':
    import sys
    filename = sys.argv[1]
    output_file = sys.argv[2]
    best, fitness, best_history = run(filename)
    with open(output_file, 'a') as f:
        f.write(f'{filename};{fitness};0;{best};{best_history}\n')