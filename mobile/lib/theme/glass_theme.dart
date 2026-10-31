import 'package:flutter/material.dart';

/// UIGlass mobile tokens. Mobile uses lightweight opaque/translucent surfaces
/// instead of desktop-style blur to preserve battery and frame performance.
const Color ink = Color(0xFF25213A);
const Color purple = Color(0xFF6C4AB6);
const Color purpleLight = Color(0xFFCBB9E8);
const Color canvas = Color(0xFFF7F5FB);
const Color muted = Color(0xFF77738B);
const Color borderColor = Color(0xFFE9E4F2);
const Color glassSurface = Color(0xF2FFFFFF);
const Color glassHighlight = Color(0xFFFFFFFF);

ThemeData buildMobileGlassTheme() {
  final scheme = ColorScheme.fromSeed(seedColor: purple).copyWith(
    primary: purple,
    secondary: purpleLight,
    surface: Colors.white,
    onSurface: ink,
  );
  return ThemeData(
    useMaterial3: true,
    scaffoldBackgroundColor: canvas,
    colorScheme: scheme,
    fontFamily: 'Roboto',
    appBarTheme: const AppBarTheme(
      backgroundColor: canvas,
      foregroundColor: ink,
      elevation: 0,
      centerTitle: false,
      surfaceTintColor: Colors.transparent,
    ),
    cardTheme: CardThemeData(
      color: glassSurface,
      elevation: 0,
      margin: EdgeInsets.zero,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(20),
        side: const BorderSide(color: borderColor),
      ),
    ),
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: glassSurface,
      indicatorColor: const Color(0xFFECE4FA),
      elevation: 0,
      labelTextStyle: WidgetStateProperty.resolveWith((states) =>
        TextStyle(
          color: states.contains(WidgetState.selected) ? purple : muted,
          fontWeight: states.contains(WidgetState.selected) ? FontWeight.w700 : FontWeight.w500,
          fontSize: 12,
        ),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: glassHighlight,
      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 16),
      hintStyle: const TextStyle(color: Color(0xFFA5A0B4)),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(16),
        borderSide: const BorderSide(color: borderColor),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(16),
        borderSide: const BorderSide(color: borderColor),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(16),
        borderSide: const BorderSide(color: purple, width: 1.5),
      ),
    ),
  );
}
