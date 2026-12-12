package com.util;

import java.util.Scanner;

public class Input {
    private static final Scanner scanner = new Scanner(System.in);

    // At the end of input (Ctrl+Z / Ctrl+D) every question answers "0", which leads back out of the menus.
    public static String text(String question) {
        System.out.print(question);
        if (!scanner.hasNextLine()) {
            return "0";
        }
        return scanner.nextLine().trim();
    }

    public static int number(String question) {
        while (true) {
            String line = text(question);
            try {
                return Integer.parseInt(line);
            } catch (NumberFormatException e) {
                System.out.println("Please type a number.");
            }
        }
    }
}
