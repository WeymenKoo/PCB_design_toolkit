"""Block library. A block is a function that draws one circuit on a sheet to docs/STANDARD.md and states every
pin's net. Pin numbers of project symbols are taken from the datasheet named in the block's docstring.
Blocks are drawn once, reviewed once, then reused; a project is a list of blocks (see hwkit.new)."""
FP = dict(
    r0402="Resistor_SMD:R_0402_1005Metric", r0805="Resistor_SMD:R_0805_2012Metric", c0402="Capacitor_SMD:C_0402_1005Metric",
    c0603="Capacitor_SMD:C_0603_1608Metric", c0805="Capacitor_SMD:C_0805_2012Metric", led="LED_SMD:LED_0603_1608Metric",
    xtal="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", tp="TestPoint:TestPoint_Pad_D1.0mm", sot236="Package_TO_SOT_SMD:SOT-23-6",
    sot23="Package_TO_SOT_SMD:SOT-23", sot223="Package_TO_SOT_SMD:SOT-223-3_TabPin2", soic8="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    lqfp48="Package_QFP:LQFP-48_7x7mm_P0.5mm", usbc="Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
    spdt="Button_Switch_SMD:SW_SPDT_PCM12", tact="Button_Switch_SMD:SW_SPST_TL3342",
    swd="Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD",
    de9="Connector_Dsub:DSUB-9_Male_Horizontal_P2.77x2.84mm_EdgePinOffset4.94mm_Housed_MountingHolesOffset7.48mm",
    jstgh4="Connector_JST:JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal", m2="MountingHole:MountingHole_2.2mm_M2",
    fid="Fiducial:Fiducial_1mm_Mask2mm")
from .usb_c_device import usb_c_device
from .ldo import ldo_3v3
from .stm32g0_core import stm32g0b1_core
from .can_fd_port import can_fd_port
