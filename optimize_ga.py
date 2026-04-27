import numpy as np
import random
import copy
def run_plan_continuous(s, p, box_inventory, n_bins, bin_size):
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
            pick_at = available[int(p[p_index] / p_window)]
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
    

def count_available(tunnel, t):
    counter = 0
    for i in range(len(tunnel)):#
        if tunnel[i] != -1 and t[tunnel[i]] > 0:
            counter += 1
    return counter

def get_available(tunnel, t):
    available = []
    for i in range(len(tunnel)):
        if tunnel[i] != -1 and t[tunnel[i]] > 0:
            available.append(i)
    return available

def create_population(pop_size, n_boxes, n_picks):
    population = []
    for i in range(pop_size):
        population.append([random.random() for _ in range(n_boxes+n_picks)])
    return population

def evaluate(population, t, n_boxes, n_bins, bin_size, colors, designs, A, L, C, D, wA, wL, wC, wD):
    population_fitness = []
    for individual in population:
        bins, changes = run_plan_continuous(individual[:n_boxes], individual[n_boxes:], t, n_bins, bin_size)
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
            l_sum += abs(changes[j][1] - L)
            c_sum += abs(sum([c[k] - C[k] for k in range(len(c))]))
            d_sum += abs(sum([d[k] - D[k] for k in range(len(d))]))
        population_fitness.append((a_sum * wA) + (l_sum * wL) + (c_sum * wC) + (d_sum * wD))    
    return population_fitness

def selection(population, population_fitness, k):
    parents = random.choices(range(len(population)), k=k)
    parents = sorted(parents, key=lambda candidate: population_fitness[candidate])
    return parents[0]

def recombine_onepoint(parentA, parentB):
    # one point
    pointA = random.randint(0, len(parentA)-1)
    offspring = parentA[:pointA]
    offspring.extend(parentB[pointA:])
    return offspring

def recombine_uniform(parentA, parentB):
    offspring = []
    for i in range(len(parentA)):
        if random.random() < 0.5:
            offspring.append(parentA[i])
        else:
            offspring.append(parentB[i])
    return offspring

def mutate(individual):
    p = 1.0 / len(individual)
    for i in range(len(individual)):
        if random.random() < p:
            individual[i] = random.random()

def ga(population_size, n_boxes, t, n_bins, bin_size, A, L, C, D, colors, designs, wA, wL, wC, wD, rc = 'op', elitism = False, time_limit = None):
    n_picks = bin_size * n_bins
    box_inventory = copy.deepcopy(t)
    n_offsprings = population_size * 4
    population = create_population(population_size, n_boxes, n_picks)
    population_fitness = evaluate(population, box_inventory, n_boxes, n_bins, bin_size, colors, designs, A, L, C, D, wA, wL, wC, wD)
    history = []
    best = []
    k = min(1, int(len(population) * 0.1))
    import time
    time_limit = 600
    start = time.time()

    while int(time.time() - start) < time_limit:
    #for i in range(100):
        # create offsprings
        offsprings = []
        for j in range(n_offsprings):
            parentA = selection(population, population_fitness, k)
            parentB = selection(population, population_fitness, k)
            offspring = []
            if rc == 'op':
                offspring = recombine_onepoint(population[parentA], population[parentB])
            else:
                offspring = recombine_uniform(population[parentA], population[parentB])
            mutate(offspring)
            offsprings.append(offspring)
        # select new population
        offspring_fitness = evaluate(offsprings, box_inventory, n_boxes, n_bins, bin_size, colors, designs, A, L, C, D, wA, wL, wC, wD)
        pool = offsprings
        pool_fitness = offspring_fitness
        if elitism:
            pool.extend(population)
            pool_fitness.extend(population_fitness)
        selected = [individual for individual in sorted(enumerate(zip(pool,pool_fitness)), key=lambda x:x[1][1])]
        population = []
        population_fitness = []
        if elitism:
            for j in range(population_size):
                if selected[j][1][0] not in population:
                    population.append(copy.deepcopy(selected[j][1][0]))
                    population_fitness.append(copy.deepcopy(selected[j][1][1]))
            missing = population_size - len(population)
            if missing > 0:
                new_individuals = create_population(missing, n_boxes, n_picks)
                new_individuals_fitness = evaluate(new_individuals, box_inventory, n_boxes, n_bins, bin_size, colors, designs, A, L, C, D, wA, wL, wC, wD)
                population.extend(new_individuals)
                population_fitness.extend(new_individuals_fitness)
        else:
            for j in range(population_size):
                population.append(copy.deepcopy(selected[j][1][0]))
                population_fitness.append(copy.deepcopy(selected[j][1][1]))
        history.append(copy.deepcopy(population_fitness[0]))
        if len(best) == 0 or population_fitness[0] < best[-1]:
            best.append(copy.deepcopy(population_fitness[0]))
        else:
            best.append(copy.deepcopy(best[-1]))
    return [(individual[1][0], individual[1][1]) for individual in sorted(enumerate(zip(population,population_fitness)), key=lambda x:x[1][1])][0], history, best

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
    best, history, best_history = ga(10, nb_boxes, box_inventory, n_bins, bin_size, A, L, C, D, colors, designs, wA, wL, wC, wD, rc='u', elitism=True)
    return best, history, best_history

if __name__ == '__main__':
    import sys
    filename = sys.argv[1]
    output_file = sys.argv[2]
    best, history, best_history = run(filename)
    with open(output_file, 'a') as f:
        f.write(f'{filename};{best[1]};0;{best[0]};{history};{best_history}\n')