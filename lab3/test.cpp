#include <iostream>
@@@@@!!$
/*
   Example of block comment
   Should be removed by preprocessor
*/

// простая функция сложения
int main() {
    int x,i = 5;
    
    
    //цикл
    while (i <= 10) {
        x += i;
        i++;
    }
    
    std::cout << "result=" << x << "\n";

    return 0;
}