from subprocess import Popen
import os
import time

def run(command):
    p = Popen(f'{command}')
    p.wait()
if __name__ == '__main__':
    shutdown_when_finished = False
    files = ['<file names>']
    path = r'<path to files>'

    # GA
    print('GA started')
    processes = []
    sub_process_path = r'<python command>'
    processes = []
    for file in files:
        filename = path + file
        outputpath = f'GA_{file}.csv'
        for j in range(3): # 30 repetitions
            for i in range(10):
                print(f'Starting GA Experiment {j*6+i} for: {file}')
                processes.append(Popen(sub_process_path + f' {filename} {outputpath}'))
                time.sleep(1)
            for i in range(len(processes)):
                print(f'Finished GA Experiment {j*6+i} for: {file}')
                processes[i].wait()

    # MA-ES
    print('MA-ES started')
    processes = []
    sub_process_path = r'<python command>'
    processes = []
    for file in files:
        filename = path + file
        outputpath = f'MAES_{file}.csv'
        for j in range(3): # 30 repetitions
            for i in range(10):
                print(f'Starting MA-ES Experiment {j*6+i} for: {file}')
                processes.append(Popen(sub_process_path + f' {filename} {outputpath}'))
                time.sleep(1)
            for i in range(len(processes)):
                print(f'Finished MA-ES Experiment {j*6+i} for: {file}')
                processes[i].wait()

    # CMA-ES
    print('CMA-ES started')
    processes = []
    sub_process_path = r'<python command>'
    processes = []
    for file in files:
        filename = path + file
        outputpath = f'MAES_{file}.csv'
        for j in range(3): # 30 repetitions
            for i in range(10):
                print(f'Starting CMA-ES Experiment {j*6+i} for: {file}')
                processes.append(Popen(sub_process_path + f' {filename} {outputpath}'))
                time.sleep(1)
            for i in range(len(processes)):
                print(f'Finished CMA-ES Experiment {j*6+i} for: {file}')
                processes[i].wait()