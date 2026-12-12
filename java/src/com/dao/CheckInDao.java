package com.dao;

import com.model.CheckIn;
import com.util.AppException;
import java.io.BufferedReader;
import java.io.FileReader;
import java.io.IOException;
import java.sql.Connection;
import java.sql.PreparedStatement;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.util.ArrayList;

public class CheckInDao {
    // One check-in per user per day: a second save for the same date updates the first.
    // A null date means today on the database server.
    private static final String UPSERT = "INSERT INTO checkins (user_id, checkin_date, mood, energy, note) "
            + "VALUES (?, COALESCE(?, CURDATE()), ?, ?, ?) AS new "
            + "ON DUPLICATE KEY UPDATE mood = new.mood, energy = new.energy, note = new.note";

    private final Connection con;

    public CheckInDao(Connection con) {
        this.con = con;
    }

    public void saveToday(int userId, int mood, int energy, String note) throws SQLException, AppException {
        try (PreparedStatement ps = con.prepareStatement(UPSERT)) {
            save(ps, userId, null, mood, energy, note);
        }
    }

    public ArrayList<CheckIn> lastDays(int userId, int days) throws SQLException {
        String sql = "SELECT id, checkin_date, mood, energy, note FROM checkins "
                + "WHERE user_id = ? AND checkin_date >= DATE_SUB(CURDATE(), INTERVAL ? DAY) "
                + "ORDER BY checkin_date DESC";
        ArrayList<CheckIn> list = new ArrayList<>();
        try (PreparedStatement ps = con.prepareStatement(sql)) {
            ps.setInt(1, userId);
            ps.setInt(2, days);
            try (ResultSet rs = ps.executeQuery()) {
                while (rs.next()) {
                    list.add(new CheckIn(rs.getInt("id"), rs.getString("checkin_date"), rs.getInt("mood"),
                            rs.getInt("energy"), rs.getString("note")));
                }
            }
        }
        return list;
    }

    // Each line is: date,mood,energy,note
    public int importCsv(int userId, String fileName) throws IOException, SQLException, AppException {
        int count = 0;
        try (BufferedReader reader = new BufferedReader(new FileReader(fileName));
                PreparedStatement ps = con.prepareStatement(UPSERT)) {
            String line;
            while ((line = reader.readLine()) != null) {
                String[] parts = line.split(",", 4);
                if (parts.length < 4) {
                    throw new AppException("Line " + (count + 1) + " should be date,mood,energy,note");
                }
                save(ps, userId, parts[0].trim(), parseScore(parts[1]), parseScore(parts[2]), parts[3].trim());
                count++;
            }
        }
        return count;
    }

    private void save(PreparedStatement ps, int userId, String date, int mood, int energy, String note)
            throws SQLException, AppException {
        if (mood < 1 || mood > 5 || energy < 1 || energy > 5) {
            throw new AppException("Mood and energy must be between 1 and 5.");
        }
        ps.setInt(1, userId);
        ps.setString(2, date);
        ps.setInt(3, mood);
        ps.setInt(4, energy);
        ps.setString(5, note);
        ps.executeUpdate();
    }

    private int parseScore(String text) throws AppException {
        try {
            return Integer.parseInt(text.trim());
        } catch (NumberFormatException e) {
            throw new AppException("'" + text.trim() + "' is not a number from 1 to 5.");
        }
    }
}
