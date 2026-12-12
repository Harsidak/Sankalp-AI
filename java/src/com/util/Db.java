package com.util;

import com.mysql.cj.jdbc.MysqlDataSource;
import java.io.FileInputStream;
import java.io.FileNotFoundException;
import java.io.IOException;
import java.sql.Connection;
import java.sql.SQLException;
import java.util.Properties;

public class Db {
    private static final String CONFIG_FILE = "db.properties";

    public static Connection connect() throws AppException, IOException, SQLException {
        Properties config = new Properties();
        try (FileInputStream in = new FileInputStream(CONFIG_FILE)) {
            config.load(in);
        } catch (FileNotFoundException e) {
            throw new AppException("Missing " + CONFIG_FILE + ". Copy db.properties.example and set your MySQL password.");
        }

        MysqlDataSource ds = new MysqlDataSource();
        ds.setServerName(config.getProperty("host", "localhost"));
        ds.setPortNumber(Integer.parseInt(config.getProperty("port", "3306")));
        ds.setDatabaseName(config.getProperty("database", "sankalp_java"));
        ds.setUser(config.getProperty("user", "root"));
        ds.setPassword(config.getProperty("password", ""));
        return ds.getConnection();
    }
}
