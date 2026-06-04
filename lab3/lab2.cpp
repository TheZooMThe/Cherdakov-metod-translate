#include <iostream>
int main() {
int x,i = 5;
while (i <= 10) {
x += i;
i++;
}
while (i <= x) {
x += i;
i++;
}
std::cout << "result=" << x << "\n";
return 0;
}
