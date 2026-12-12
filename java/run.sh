#!/bin/sh
cd "$(dirname "$0")" || exit 1
case "$(uname -s)" in
    MINGW* | MSYS* | CYGWIN*) SEP=";" ;;
    *) SEP=":" ;;
esac
mkdir -p out
javac -cp "lib/*" -d out src/Main.java src/com/dao/*.java src/com/model/*.java src/com/util/*.java || exit 1
java -cp "out${SEP}lib/*" Main
