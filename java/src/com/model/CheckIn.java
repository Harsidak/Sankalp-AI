package com.model;

public class CheckIn extends Entity {
    private final String date;
    private final int mood;
    private final int energy;
    private final String note;

    public CheckIn(int id, String date, int mood, int energy, String note) {
        super(id);
        this.date = date;
        this.mood = mood;
        this.energy = energy;
        this.note = note;
    }

    @Override
    public void show() {
        String bar = "#".repeat(mood);
        System.out.printf("%s  mood %-5s %d/5   energy %d/5   %s%n", date, bar, mood, energy, note == null ? "" : note);
    }
}
