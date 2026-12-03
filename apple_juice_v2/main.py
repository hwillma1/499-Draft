from simulation.production_line import AppleJuiceProductionLine

def main():

    line = AppleJuiceProductionLine()

    print("\nInitial system status")

    print(line.get_status())

    print("\nStarting Production")
    line.start()

    for _ in range(10):
        line.update()

    print("\nStatus after 10 simulation steps")
    print(line.get_status())

    print("\nStopping Production")
    line.stop()

    print("\nFinal system status")
    print(line.get_status())

    print("\nEvent Log")
    for event in line.events:
        print(event)

if __name__ == "__main__":
    main()