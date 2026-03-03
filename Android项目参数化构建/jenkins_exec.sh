#!/bin/bash
# Malio jenkins build script
# Date 2021/12/09

export project_custom="T1Z-Haibianli"
export build_branch="IoTSDK"
export build_is_mp="false"
export build_remake_ota="true"
export build_commit_id="/"
export build_is_force="true"
echo `pwd`
#项目工作目录
export project_work_name="ma_t1_lite_64"
#回到脚本所在目录
#cd ..

#执行编译脚本
source ./build_sign-jenkins.sh
