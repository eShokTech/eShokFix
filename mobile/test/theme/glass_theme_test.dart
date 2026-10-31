import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:eshokfix_mobile/theme/glass_theme.dart';

void main() {
  test('mobile UIGlass keeps the approved eShokFix identity', () {
    final theme = buildMobileGlassTheme();
    expect(theme.colorScheme.primary, purple);
    expect(theme.scaffoldBackgroundColor, canvas);
    expect(theme.cardTheme.elevation, 0);
    expect(theme.cardTheme.shape, isA<RoundedRectangleBorder>());
    expect(theme.inputDecorationTheme.filled, isTrue);
  });

  testWidgets('mobile UIGlass theme builds without layout exceptions', (tester) async {
    await tester.pumpWidget(MaterialApp(
      theme: buildMobileGlassTheme(),
      home: Scaffold(
        appBar: AppBar(title: const Text('eShokFix')),
        body: const Card(child: Padding(
          padding: EdgeInsets.all(16),
          child: Text('Superficie UIGlass'),
        )),
      ),
    ));
    expect(find.text('eShokFix'), findsOneWidget);
    expect(find.text('Superficie UIGlass'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });
}
