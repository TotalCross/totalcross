# Copyright (C) 2026 Amalgam Solucoes em TI Ltda
#
# SPDX-License-Identifier: LGPL-2.1-only

# Generate the test runner in a temporary directory, outside the app project.
require 'xcodeproj'

project = Xcodeproj::Project.new('Tests.xcodeproj')
target = project.new_target(:ui_test_bundle, 'SceneTests', :ios, '17.0')
target.add_file_references([project.new_file('SceneTests.swift')])
target.build_configurations.each do |config|
  config.build_settings['GENERATE_INFOPLIST_FILE'] = 'YES'
  config.build_settings['PRODUCT_BUNDLE_IDENTIFIER'] = 'org.totalcross.sceneprobe.tests'
  config.build_settings['SWIFT_VERSION'] = '5.0'
end
project.save
scheme = Xcodeproj::XCScheme.new
scheme.add_build_target(target)
scheme.add_test_target(target)
scheme.save_as(project.path, 'SceneTests')
