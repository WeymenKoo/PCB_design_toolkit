<!-- Weymen's own guide, "How To Altium The AeroDesign Way" (UBC AeroDesign), text only: screenshots removed. Empty headings are sections he had not written yet. -->
# How To Altium The AeroDesign Way

The goal of this document is to establish guidelines for designing hardware using Altium Designer, that way we can ensure a certain ‘quality’ is achieved, and make all our designs uniform. 

This is **NOT a tutorial nor industry standard** on hardware design or on using Altium Designer, but rather a bunch of points to consider when designing your hardware, and some guidelines to follow and reference that have worked for us in the past. This document assumes you already know the basics of circuit/PCB design.

# **Component Selection (Window shopping)**

By this point you should already have a complete picture of what it is you plan to make, keep in mind this is not circuit design as that should’ve been completely done by now:

* **Requirements** are things your circuit board must accomplish, for example:  
  * Linear mosfets must have a junction-to-case thermal resistance of X°C/W;  
  * Certain resistors need to be of 0.1% tolerance and dissipate a maximum of 25W;  
  * Component needs to be rated for 30V;  
  * The integrated circuit (IC, or chip) needs to be in stock and be an active product;  
* **Constraints** are things beyond your control that you have to design around, for example:  
  * Components must be from JLCPCB’s stock, Mouser, or Digikey;  
  * PCB overall footprint must be L✕W✕H mm, hence you minimize component physical sizes;  
* **Goals** are things that are good to have and mostly (not always) qualitative, for example:  
  * The more precise the resistor, the better, but X% is good enough;  
  * The smaller the components the better;  
  * SMD preferred for aesthetics reasons;

The above are just examples. Your project specifications should be used to drive your component selection process. This step is usually done in tandem with schematic capture in the next section.

## Deciding on a footprint (aka Package)

### Through hole (THT)

|  | Easy to solder and desolder (rework); Robust; You intend to swap it out in the future: Experimental design; Component is prone to breaking; High power components; Not ideal for small, dense PCB projects; Not as aesthetically pleasing as SMD; |
| :---- | :---- |

### Surface mount (SMD)

| (screenshot) | Compact, the biggest reason; Harder to rework, unless you have skill; Looks better; Used frequently; |
| :---- | :---- |

In AeroDesign practice, SMD components are usually chosen to be easy to rework. The common size we use are as follows:

**0402:** For compact PCBs, as small as we will go since our projects don’t demand compactness.

**0603:** Common size to use if you can’t decide on a size just use this. 

**\>0805:** Anything bigger than 0805 is either required to handle a significant amount of current, power, or be hand solderable. Usually MLCC capacitors in the μ-farads range will be larger in size.

\*\*\* Tip, a 1206 component will be compatible with a 1210 footprint.\*\*\*

For ICs, the picture on the right isn’t comprehensive, but will cover the most common ones. Generally, **BGA or QFN packages aren’t preferred** unless given no choice, since they require a hotplate or hot air gun to assemble or rework, and are impossible to visually inspect. 

There are some industry standard pinouts for dual or quad op amps, meaning the pinout is the same for multiple devices from different manufacturers or specs. This is noteworthy as sometimes it is desirable to swap out an op amp for another with better specs for experimental designs. 

## Supplier considerations

### **JLCPCB parts : [https\://jlcpcb.com/parts](https://jlcpcb.com/parts)**

As we are manufacturing the PCBs with JLC PCB, it is cheaper and easier to also let them handle the assembly process, hence their parts library should be the primary supplier to consider when designing a circuit board.   
   
**Basic components** are chosen whenever possible. They are frequently used parts like chip resistors, chip capacitors etc. They have already been loaded on Pick\&Place machines and occupy the same feeder, so the operator doesn't need to keep swapping them in and out, thus there's no labor cost.

**For Extended components**, the operator needs to mount the feeders manually, which increases the labor cost, they charge **\$3 per** extended component. 

### **Digikey**

Digikey is pretty popular, but the parts are relatively expensive compared to  JLCPCB parts. It is not advisable to order through Digikey **unless:**

* The part is critical and its alternative couldn’t be found on JLCPCB parts;  
* You have a lot of stuff ready to order on Digikey (to make shipping/import cost more efficient);  
* You URGENTLY need something.

Digikey can also be used to download component models, footprint, and symbols to be imported into Altium. 

## Components library and components creation

(not written yet)

# **Schematic Capture (To the drawing board)**

Schematic is a required process in hardware design and is used in Altium to create the connections for the PCB design stage. This is what most people who want to know technical details about your project care about.

## Formatting of sheet

**Visible Grid:** Recommended, makes things look more organized. Use mils for units because most symbols from the manufacturer’s part search were designed in mils, so your parts can be misaligned with the grid if you decided to use mms. It’s your preference.

**Snap Grid:** Make it the same as settings for visible grid, please use snap so things are organized.

**Sheet Size:** If the sheet is printed, just use A4. If not then it doesn't matter, make it reasonable so it's not stupid big nor crammed.

**Title Block:** Not required for AeroDesign stuff since we are not distributing our designs to any 3rd party. You can do it if you wanna conform to the industry or showcase your project to your github or sth.

**Margin and Zones:** Also doesn’t matter.

For projects that involve multiple PCBs, lots of functionalities, complex in general, it is good to separate them into multiple sheets based on their functionality. Like this: 

## Conveying design intent to PCB designers, documentations

(screenshot)  
\* Note the above design is only for reference and might not be functional.

In order to make the design readable, it is advisable to separate the schematic into **functional blocks**. For example, the circuitry responsible solely for current sensing is grouped into a block, circuitry responsible for power supply is in another, etc etc.  

The goal of a schematic is to communicate technical information about a device as fast as possible. The ideal schematic should include all the information that the user, PCB designers, or other people on your engineering team need to be part of the design process. This includes (not limited to):

* Maximum input/output voltage;  
* Maximum current/power handling;  
* Napkin calculations for critical parameters (i.e. expected power dissipation, switching frequencies);  
* Critical specs of a device (i.e. ADC resolution, I2C address, % of resistor);  
* Thicker wire width for large traces;  
* Special considerations for the assembly process (i.e. thermal isolation, connectors);  
* See below for a not so good example 👇👇👇👇👇👇.

(screenshot)  
\* This schematic is not the best since it has too much info on one sheet, the ideal solution would be to separate them into different sheets. 

## Other things to do

Phil’s Lab Video on schematic tips and tricks that basically says the same thing as below:   
[https\://www\.youtube.com/watch?v=ywBPm7TMpfk\&list=LL\&index=1](https://www.youtube.com/watch?v=ywBPm7TMpfk&list=LL&index=1)  

**Net Labels for Every Single Net**:

* **Purpose**: Net labels make PCB routing and layout easier by clearly identifying connections.   
* **Path**: Place \> Net Label (or press 'P', then 'N').

**Basic Napkin Calculations for Critical Components (Explained earlier):**

* **Purpose**: Ensure that component values are within the required specifications.  
* **Path**: Perform calculations manually or use simulation tools within Altium Designer to verify component values.

**Symbols for Parts with Large Number of IOs Arranged Logically**:

* **Purpose**: Enhances readability and ease of use.  
* **Path**: When creating or editing a component symbol, arrange pins logically in the symbol editor.

**Ground or Negative Potential Faces Down, Positive Potential Faces Up**:

* **Purpose**: Conforms to standard schematic design practices.  
* **Path**: “Space bar’ to manually orient components when placing them to ensure this standard.

**Make Overcrossing Lines Hop Over**:

* **Purpose**: Avoids confusion about connections.  
* **Path**: Tools \> Preferences \> Schematic \> General \> Check "Display Crossovers".

**Limit to 3 Junctions on a Node**:

* **Purpose**: Prevents connectivity issues. If you have 4 junctions, it will still show up as a node (a blue ball in Altium) even though one of the connections might be slightly unconnected.  
* **Path**: Manually ensure no more than three junctions are made when placing wires.

**Logical Placement of Components**:

* **Purpose**: Reflects the physical PCB layout in the schematic for easier understanding and design transfer.  
* **Path**: Arrange components in the schematic to mirror their physical placement on the PCB.

**Color Code Similar Nets**:

* **Purpose**: Groups similar signal groups for better visualization and debugging, they are also color coded in the PCB editor.  
* **Path**:  
  1. Select the net you want to color.  
  2. Right-click \> Properties \> General \> Select the color box next to ‘Physical Name’.  
* **Example**: You might color all power nets in red and ground nets in black. You can also change the line (wire) thickness to indicate high current.

# **PCB Layout (Michelangelo-ing)** 

PCB design is to sculpt your actual physical hardware. This section will only go over simple stuff and for 2 or 4 layers board, nothing specific like high speed signal, mixed signal, RF hardware design, etc will be discussed in detail, you can go look up and learn by yourself. 

## General good practice

## Design rules (Constraint manager)

## Stackups, Copper Planes

## Components placement

### Analog and Digital components

### Decoupling Capacitors

### Switching components

### Magnetic components

### RF components

### Thermal management 

## Grounding

## Silkscreen

## Test Points, Mounting holes, Interface with outside world

## 

## 

# **PCB Routing (Fancy line drawing)**

## General good practice

## Trace width

IPC 2221 standard for sizing PCB trace for current and heat. Can use online calculators to do this: [https\://resources.altium.com/p/ipc-2221-calculator-pcb-trace-current-and-heating](https://resources.altium.com/p/ipc-2221-calculator-pcb-trace-current-and-heating) 

There are other considerations for more advanced design that requires controlled impedance, this one you can go learn on your own.

## Copper pours

## Vias

## 

# **Manufacturing and Assembly (Outsourcing)**

## Gerber X2 Files

1. With the PCB file open: File \-\> Fabrication Outputs \-\> Gerber X2 Files  
   1. You can google what the difference is between Gerber and GerberX2, one is the newer version.  
2. Just do what the pic says.

3. Within your Project Outputs folder inside your Altium project folder, compress all files ending in **.gbr** into a zip folder and name it starting with (**GBR *project name .*zip**).

## Pick and Place

1. Pick and place file is an excel file specifying the XY coordinates of your components and its orientation. This is for the robot at your PCB fab to know how to assemble your PCBAs.  
2. Format the settings like this. **This worked for JLCPCB, but make sure to check your specific PCB fab’s requirements.** For reference this is JLCPCB’s requirements: [https\://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly](https://jlcpcb.com/help/article/pick-place-file-for-pcb-assembly)   
3. Again, your pick and place .csv file can be found within your Project Outputs folder inside your Altium project folder.

## 

## Bill of Material (BOM) Creation

Bill of material is a list of parts and materials needed to complete an assembly. In the case of PCBA, it includes the part numbers and the quantity of components you need. **Make sure to check your specific PCB fab’s requirements.**

JLC PCB BOM Requirements: [https\://jlcpcb.com/help/article/bill-of-materials-for-pcb-assembly](https://jlcpcb.com/help/article/bill-of-materials-for-pcb-assembly) 

Steps to create BoM:

1. Finish your schematic, you should already have your components selected and designed (values of passives).   
2. Consolidate your BoM, choose components that are similar in functionalities to be the same part.   
   1. For instance don’t pick 2 LDO of different part numbers, or pick two different 100nF from different manufacturers.  
3. Generate the BoM in Altium designer.  
4. Do these settings, select 1 production quantity for now as you will change it to the appropriate number once you’re checking out at Digikey or JLCPCB.   
   1. Select USD since that’s what JLCPCB uses, select CAD if you’re ordering from digikey.  
5. Select these columns in Altium when exporting, **manually enter the JLCPCB part numbers or Digikey part numbers** as their auto matching is unreliable and can give you the wrong parts sometimes.  
6. Again, your BoM.csv file can be found within your Project Outputs folder inside your Altium project folder.

## Outjob Files

(screenshot)

Creating Outjob Files so that you can just **press F9** everytime you make minor updates to the project files and have Altium output your fabrication and assembly files all in one go. [https\://my.altium.com/altium-designer/getting-started/creating-outjob-file](https://my.altium.com/altium-designer/getting-started/creating-outjob-file) 

* Schematic doc output: [https\://my.altium.com/altium-designer/getting-started/schematic-documentation-outputs](https://my.altium.com/altium-designer/getting-started/schematic-documentation-outputs)   
* Fabrication output : [https\://my.altium.com/altium-designer/getting-started/fabrication-files-outputs](https://my.altium.com/altium-designer/getting-started/fabrication-files-outputs)   
* Assembly output: [https\://my.altium.com/altium-designer/getting-started/assembly-data-outputs](https://my.altium.com/altium-designer/getting-started/assembly-data-outputs) 

1) Right click project \-\> Add New to Project-\> Output Job File  
2) Click \[Add New Assembly Outputs\] \-\> Generate pick and place files \-\> select your pcb  
3) Click \[Add New Fabrication Outputs\] \-\> Gerber X2 Files \-\> select your pcb  
4) Click \[Add New Report Output\] \-\> Bill of Materials   
5) Everything else is optional.  
6) Under Output Containers click Folder Structure  
- Selecting the folder to be manually managed allows you to select any location on your computer to save these files to.  
7) In the Enabled column, check off the relevant files  
8) Hit Generate and Publish when you’re ready

(screenshot)  
*Example Setup* 

## JLC PCB Checkout

### PCB settings

(screenshot)  
All the boxes should be automatically entered when you drag and drop your compressed zip gerber files into the box. 

Board price increases when your board is larger than 100x100 mm. Design smaller than that if possible. The minimum order quantity is 5 boards, select that for prototype.

You don’t need to select Aerospace for Aerodesign projects or personal projects. I know but unfortunately we are not there yet.

**CHECK YOUR GERBER IN THE GERBER VIEWER to make sure you uploaded the right file and it exports correctly from Altium  \!\!\!\!\!\!\!\!**

### 

### (screenshot)

Select LeadFree HASL for surface finish, others can be left as is, unless you have specific needs. Changing the default setting generally adds unnecessary costs. 

(screenshot)

Choose these settings unless you know what you are doing. 

(screenshot)

Choose these unless you know what you are doing. Turn on PCB Assembly if you would like JLC PCB to assemble your PCBs for you, this is generally cheaper than ordering from Digikey and assembling yourself. 

(screenshot)  
**Select Standard to Allow For Assembly on Both Sides**

Select 2 PCBA quantities unless you really need 5, try to do single layer design unless space is a real constraint and you can justify it. Leave everything else as shown.

(screenshot)

Leave these as is unless you know what you are doing.  
Stencils are only needed if you plan to assemble yourself.

### 

### Component orientation

(screenshot)

Drag and Drop your BoM and Pick and Place file into these boxes (CPL File). Click Process. Sometimes it will throw errors at you if you have components in your BoM that don't match your pick and place file, check and make sure the designators in your BoM exist in your Pick and Place.

(screenshot)

Common BoM errors, when you list parts of the same value in different rows in your excel BoM, this should be fine as JLCPCB will consolidate them as the same part, but be aware.

(screenshot)

Some parts are special and cost more to assemble, usually these are parts that can’t be reflowed or wave soldered, or they are just very exotic. You can compare whether it is cheaper to order on digikey (+shipping) or just pay extra and let JLC PCB solder it for you.

**MAKE SURE TO CHECK THAT YOUR PARTS and QUANTITIES ARE CORRECT IN THIS SECTION, although you should’ve checked this back when you were manually entering part numbers into your BoM.**  
**(screenshot)**

**ALSO VERY IMPORTANT,** manually check and make sure all components are oriented correctly, some parts are pretty obvious on their orientation and JLC PCB engineers will assemble them for you, but ambiguous parts like ICs or Diodes, they can be assembled wrong if you didn’t check here.

### 

### Shipping

Select this when checkout. 

(screenshot)

Check your order quantities.

(screenshot)

For less shipping trouble, just choose this and trust me it is worth the price for less headache, it will just show up at your door without you having to go to a shipping center out in nowhere and line up and pay for customs or what not.

Pay.

## 

## Digikey Checkout

When buying things on Digikey, you can create a list (A shareable BoM) or just add parts to a cart and just checkout that way.

Use a list if you have a large assemblies or assemblies for a PCBA, use a cart if you just have a handful of things to order for various things.

For cart, just do this, check to see if other people are also buying, **it's more economical to checkout when you reach the \$100 free shipping threshold**:  
Just pick Fedex, that seems like the only choice anyway. The rest is pretty self explanatory I won't explain here.

Pay.

# **Imports/Exports** 

## Importing KiCad Files

First you’ll need to have the KiCad Importer extension installed. 

Go to extensions and updates (can be found on the top right) and then software extensions. **Install KiCad Importer.**  
**(screenshot)**

Once installed go to File \-\> Import Wizard

(screenshot)

Next hit Add and add your .sch and .kicad\_\_\_\_ files. Confirm the import options and then wait until import is complete. The imported files can then be found in your project navigator.  
(screenshot)  
*Finished Importing ANT\_Flow\_Sensor\_Integration\_PCB\_v1\_shimOnly*

## Multiboard Assembly

[Designing with Multiple PCBs \| Altium Designer 25 Technical Documentation](https://www.altium.com/documentation/altium-designer/multi-board-design#structure-of-a-multi-board-design-project)

Create a new multiboard project. Go to File \-\> New \-\> Project and select multiboard. The new multiboard assembly should appear in your project navigator (left panel)

Right click the project and select Add New to Project \-\> Multi-board Schematic. Save the new multiboard schematic

(screenshot)

