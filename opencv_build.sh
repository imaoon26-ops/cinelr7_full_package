
#!/bin/bash
set -e
sudo apt update && sudo apt upgrade -y
sudo apt install -y build-essential cmake git pkg-config libjpeg-dev libpng-dev libtiff-dev \
    libavcodec-dev libavformat-dev libswscale-dev libv4l-dev libxvidcore-dev libx264-dev \
    libgtk-3-dev libatlas-base-dev gfortran python3-dev python3-numpy python3-pip \
    libopenblas-dev liblapack-dev libhdf5-dev libopencl-dev ocl-icd-opencl-dev clinfo
cd $HOME
OPENCV_VERSION="4.7.0"
git clone --depth 1 -b $OPENCV_VERSION https://github.com/opencv/opencv.git
git clone --depth 1 -b $OPENCV_VERSION https://github.com/opencv/opencv_contrib.git
mkdir -p build_opencv && cd build_opencv
cmake -D CMAKE_BUILD_TYPE=RELEASE \
      -D CMAKE_INSTALL_PREFIX=/usr/local \
      -D OPENCV_EXTRA_MODULES_PATH=$HOME/opencv_contrib/modules \
      -D BUILD_EXAMPLES=OFF \
      -D BUILD_opencv_python3=ON \
      -D WITH_OPENCL=ON \
      -D ENABLE_NEON=ON \
      -D WITH_V4L=ON ..
make -j$(nproc)
sudo make install
sudo ldconfig
echo "OpenCV build complete."
