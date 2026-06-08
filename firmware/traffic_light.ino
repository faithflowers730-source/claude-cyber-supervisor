/*
 * 红绿灯赛博监工 — Arduino 端固件
 * =============================================
 * 功能：接收串口指令，控制红黄绿三色 LED。
 *
 * 引脚定义：
 *   红灯 — D5
 *   黄灯 — D6
 *   绿灯 — D7
 *
 * 协议（9600 bps 8N1）：
 *   上位机通过串口发送单字符指令：
 *     'R' → 红灯亮（忙碌 / 不可打扰）
 *     'Y' → 黄灯亮（思考中 / 等待）
 *     'G' → 绿灯亮（空闲 / 可接近）
 *     'O' → 全灭
 *     'A' → 全亮（自检 / 演示模式）
 *
 * 连线示例（共阴极或共阳极 LED 模块）：
 *   Arduino   LED Module
 *   D5    →   R
 *   D6    →   Y
 *   D7    →   G
 *   GND   →   GND（共阴）或 VCC（共阳，需改 OUTPUT 逻辑）
 */

#define PIN_RED    5
#define PIN_YELLOW 6
#define PIN_GREEN  7

void setup() {
  // 初始化引脚为输出
  pinMode(PIN_RED,    OUTPUT);
  pinMode(PIN_YELLOW, OUTPUT);
  pinMode(PIN_GREEN,  OUTPUT);

  // 启动时全灭
  allOff();

  // 初始化串口
  Serial.begin(9600);
  while (!Serial) {
    ; // 等待串口就绪（部分 Arduino 需要）
  }

  // 启动自检：依次闪烁
  blinkTest();

  Serial.println(F("READY"));   // 通知上位机初始化完成
}

void loop() {
  if (Serial.available() > 0) {
    char cmd = Serial.read();

    // 忽略空白字符
    if (cmd == '\n' || cmd == '\r' || cmd == ' ') {
      return;
    }

    // 统一转为大写
    if (cmd >= 'a' && cmd <= 'z') {
      cmd -= 32;
    }

    switch (cmd) {
      case 'R': setLights(HIGH, LOW,  LOW ); break;   // 仅红灯
      case 'Y': setLights(LOW,  HIGH, LOW ); break;   // 仅黄灯
      case 'G': setLights(LOW,  LOW,  HIGH); break;   // 仅绿灯
      case 'O': allOff();                     break;   // 全灭
      case 'A': allOn();                      break;   // 全亮
      default:                                 break;   // 未知指令，忽略
    }
  }
}

// --------------- 辅助函数 ---------------

void setLights(int r, int y, int g) {
  digitalWrite(PIN_RED,    r);
  digitalWrite(PIN_YELLOW, y);
  digitalWrite(PIN_GREEN,  g);
}

void allOff() {
  setLights(LOW, LOW, LOW);
}

void allOn() {
  setLights(HIGH, HIGH, HIGH);
}

// 启动自检：红灯→黄灯→绿灯→全灭，每步 300ms
void blinkTest() {
  setLights(HIGH, LOW, LOW);   delay(300);
  setLights(LOW, HIGH, LOW);   delay(300);
  setLights(LOW, LOW, HIGH);   delay(300);
  allOff();
}
