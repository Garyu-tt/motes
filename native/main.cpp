// MOTES native framework bootstrap. See LICENSE.
#include <cppmicroservices/Framework.h>
#include <cppmicroservices/FrameworkFactory.h>
#include <chrono>
#include <exception>
#include <iostream>
#include <string>

int main(int argc, char** argv) {
    try {
        auto framework = cppmicroservices::FrameworkFactory().NewFramework();
        framework.Start();
        std::cout << "MOTES native framework started" << std::endl;
        if (!(argc == 2 && std::string(argv[1]) == "--probe")) {
            std::cout << "Local framework only; type quit or close stdin." << std::endl;
            std::string line;
            while (std::getline(std::cin, line) && line != "quit") {}
        }
        framework.Stop();
        framework.WaitForStop(std::chrono::milliseconds::zero());
        std::cout << "MOTES native framework stopped" << std::endl;
        return 0;
    } catch (const std::exception& e) {
        std::cerr << e.what() << std::endl;
        return 1;
    }
}
