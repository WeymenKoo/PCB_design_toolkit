<!-- From Weymen's EE logbook (Obsidian), `02 Procedures/Molex MX150 Crimping and Depinning.md`. His own notes. -->
> [!tip] Quick answer
> Pull the red CPA tab, push the black retainer down, separate. To de-pin, remove the white TPA, then release each terminal with the pin tool.

## Where it's used at Dometic
HCU comms, GCU digital IO pins, GCU latch, GCU coolant pump. Available in many sizes and pin counts.

## Orientation
Female is the top row, male is the bottom row. Get this wrong and the pinout mirrors.

## Tools
- MX150 crimper — third drawer of the crimper toolbox
- **Note:** the MX150L uses a *different* crimper, second drawer. See Molex MX150L Differences.
- Molex pin extraction tool
- Needle-nose pliers
- Small flat-head screwdriver

## Disconnecting a mated pair
1. Pull the red Connector Position Assurance (CPA) tab out.
2. Push the black retainer on the female housing down.
3. Pull the two connectors apart.

To connect, reverse the sequence — CPA goes in last, and it only seats if the connector is fully mated. That's the whole point of it.

## De-pinning a male connector
1. Pinch the retention tab with needle-nose pliers.
2. Pull the white Terminal Position Assurance (TPA) out.
3. Insert the pin tool into the circular hole for the target terminal.
4. Withdraw the terminal from the back of the housing.

## De-pinning a female connector
Same sequence, except step 1–2: use a flat-head screwdriver to pry the release area, then pull the white TPA out.

## Note on interface seals
The interface seal can sometimes be removed to make connecting and disconnecting easier. **Only do this on harnesses you don't care about** — a bench mule, not anything going into a product or a test that involves moisture.

## Verification
- Tug test on each terminal after inserting
- TPA fully seated
- CPA seats without force when mated

## Related
- IPC 620 Crimp Standard
