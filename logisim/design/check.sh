#!/bin/sh
# Regenerates the circuit, checks Logisim's truth table against table T1 and renders the schematic.
J="${LS247_JRE:-/e/ST/STM32CubeIDE_2.1.1/STM32CubeIDE/plugins/com.st.stm32cube.ide.jre.win64_3.4.200.202601091518/jre}/bin"
JAR="${LOGISIM_JAR:-/e/logisim-evolution/app/logisim-evolution-4.1.0-all.jar}"
cd "$(dirname "$0")" || exit 1
python gen_logisim.py ../ls247_nand.circ || exit 1
"$J/java.exe" -jar "$JAR" -t table ../ls247_nand.circ > table.txt 2>/dev/null
python compare.py table.txt || exit 1
mkdir -p ../../docs/images
"$J/java.exe" -cp "$JAR" Render.java ../ls247_nand.circ ../../docs/images/ls247-nand-logisim-schematic.png 1.5
